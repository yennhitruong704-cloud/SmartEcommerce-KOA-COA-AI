import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from config import Config
from services.recommendation_service import recommendation_service_instance
from optimization.experiment import run_comparative_experiment
from user_profiling.user_profile import user_profile_analyzer

app = Flask(__name__)
CORS(app)

@app.route('/health', methods=['GET'])
def health_check():
    params = recommendation_service_instance.best_params or {}
    return jsonify({
        "status": "healthy",
        "service": "E-Commerce Recommendation AI Engine (KOA/COA + CF)",
        "version": "2.0.0",
        "algorithm": params.get("algorithm", "KOA -> COA Hybrid Sequential Optimization"),
        "config_source": params.get("config_source", "best_weights.json"),
        "updated_at": params.get("updated_at"),
        "weights": {
            "W1": params.get("w_view"),
            "W2": params.get("w_cart"),
            "W3": params.get("w_purchase"),
            "W4": params.get("w_rating", 1.0)
        },
        "parameters": {
            "w_view": params.get("w_view"),
            "w_cart": params.get("w_cart"),
            "w_purchase": params.get("w_purchase"),
            "alpha": params.get("alpha"),
            "beta": params.get("beta"),
            "gamma": params.get("gamma")
        }
    }), 200

@app.route('/api/profile/<int:user_id>', methods=['GET'])
def get_user_profile_api(user_id):
    try:
        profile_data = user_profile_analyzer.get_user_profile(user_id=user_id)
        if profile_data.get("status") == "error":
            return jsonify(profile_data), 404
        return jsonify(profile_data), 200
    except Exception as e:
        app.logger.error(f"Error generating profile for user {user_id}: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recommend', methods=['POST'])
def recommend_products():
    try:
        data = request.get_json()
        if not data or 'UserId' not in data:
            return jsonify({"status": "error", "message": "Missing required field: UserId"}), 400

        user_id = int(data['UserId'])
        top_n = int(data.get('TopN', 5))

        recommended_ids = recommendation_service_instance.get_recommendations(user_id=user_id, top_n=top_n)

        return jsonify({
            "status": "success",
            "userId": user_id,
            "recommendedProductIds": recommended_ids,
            "message": f"Successfully retrieved top {len(recommended_ids)} product recommendations."
        }), 200
    except Exception as e:
        app.logger.error(f"Error processing recommendation request: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recommend/content-based', methods=['POST'])
def recommend_content_based_api():
    try:
        data = request.get_json() or {}
        if 'UserId' not in data:
            return jsonify({"status": "error", "message": "Missing required field: UserId"}), 400

        user_id = int(data['UserId'])
        top_n = int(data.get('TopN', 5))

        recommendations = recommendation_service_instance.get_content_based_recommendations(user_id=user_id, top_n=top_n)

        return jsonify({
            "status": "success",
            "userId": user_id,
            "recommendationType": "Content-Based",
            "recommendedProducts": recommendations,
            "message": f"Successfully retrieved top {len(recommendations)} content-based recommendations."
        }), 200
    except Exception as e:
        app.logger.error(f"Error in Content-Based recommendation: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recommend/hybrid', methods=['POST'])
def recommend_hybrid_api():
    """
    Fast Real-Time Hybrid Recommendation (< 50ms).
    Uses pre-converged KOA-COA weights (W1, W2, W3, W4) from in-memory cache / best_weights.json
    and loads ONLY the target user's latest interactions from SQL Server UserInteractions table.
    """
    try:
        data = request.get_json() or {}
        if 'UserId' not in data:
            return jsonify({
                "status": "error",
                "message": "Missing required field: UserId"
            }), 400

        user_id = int(data['UserId'])
        top_n = int(data.get('TopN', 5))
        alpha = float(data['alpha']) if data.get('alpha') is not None else None
        beta = float(data['beta']) if data.get('beta') is not None else None
        gamma = float(data['gamma']) if data.get('gamma') is not None else None

        result = recommendation_service_instance.get_hybrid_recommendations(
            user_id=user_id,
            top_n=top_n,
            alpha=alpha,
            beta=beta,
            gamma=gamma
        )

        recommended_products = result.get("recommendedProducts", [])
        recommended_ids = [int(p["productId"]) for p in recommended_products]
        recommendations_with_reason = result.get("recommendations", [
            {"productId": int(p["productId"]), "reason": p.get("reason", "Sản phẩm nổi bật được đánh giá cao")}
            for p in recommended_products
        ])

        return jsonify({
            "status": "success",
            "userId": user_id,
            "recommendationType": "Hybrid (CF + CB + Popularity) [Cached KOA-COA Weights + Explainable AI]",
            "executionTimeMs": result.get("executionTimeMs", 0.0),
            "weights": result.get("weights", {}),
            "interactionWeights": result.get("interactionWeights", {}),
            "excludedSeenCount": result.get("excludedSeenCount", 0),
            "recommendations": recommendations_with_reason,
            "recommendedProductIds": recommended_ids,
            "recommendedProducts": recommended_products,
            "message": f"Retrieved top {len(recommended_products)} explainable hybrid recommendations in {result.get('executionTimeMs', 0.0)}ms."
        }), 200

    except Exception as e:
        app.logger.error(f"Error in Hybrid recommendation: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/api/train-weights', methods=['POST'])
def train_weights_api():
    """
    Dedicated Endpoint to run full KOA-COA optimization loop to update best_weights.json
    and refresh in-memory weights cache without blocking real-time recommendations.
    Supports synchronous or background execution (`{"background": true}`).
    """
    try:
        data = request.get_json(silent=True) or {}
        num_agents = int(data.get('num_agents', 10))
        iterations = int(data.get('iterations', 10))
        run_in_background = bool(data.get('background', False))

        if run_in_background:
            def _bg_job():
                recommendation_service_instance.train_koa_coa_weights(
                    num_planets=num_agents,
                    num_coatis=num_agents,
                    max_iter_koa=iterations,
                    max_iter_coa=iterations
                )
            thread = threading.Thread(target=_bg_job, daemon=True)
            thread.start()
            return jsonify({
                "status": "accepted",
                "message": "KOA-COA weight optimization started in background. best_weights.json and in-memory cache will update upon completion."
            }), 202

        result = recommendation_service_instance.train_koa_coa_weights(
            num_planets=num_agents,
            num_coatis=num_agents,
            max_iter_koa=iterations,
            max_iter_coa=iterations
        )

        return jsonify({
            "status": "success",
            "updated_at": result.get("updated_at"),
            "total_runtime_seconds": result.get("total_runtime_seconds"),
            "weights": result.get("weights"),
            "best_parameters": result["final_solution"]["best_parameters"],
            "best_fitness": result["final_solution"]["best_fitness"],
            "message": "KOA-COA optimization completed and saved to config/best_weights.json."
        }), 200

    except Exception as e:
        app.logger.error(f"Error in /api/train-weights: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/api/ai-metrics', methods=['GET'])
def get_ai_metrics_api():
    """
    Admin AI Dashboard Endpoint: Returns KOA-COA convergence history (iteration 1 -> N),
    model component weights (W1: User-KNN, W2: Item-KNN, W3: Content-Based, W4: Quality),
    behavior weights (View, AddToCart, Purchase), execution time (ms),
    and ranking metrics (Precision@10, Recall@10, NDCG@10).
    """
    try:
        summary = recommendation_service_instance.get_ai_metrics_summary()
        return jsonify(summary), 200
    except Exception as e:
        app.logger.error(f"Error in /api/ai-metrics: {str(e)}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/api/retrain', methods=['POST'])
def retrain_model():
    """
    Admin Tuning Endpoint: Receives configuration parameters from Admin
    (iterations, pop_size, w_view, w_cart, w_purchase), runs KOA-COA hybrid optimization,
    updates config/best_weights.json and in-memory cache, and returns the new convergence result.
    """
    try:
        data = request.get_json(silent=True) or {}
        iterations = max(2, min(30, int(data.get('iterations', 6))))
        pop_size = max(3, min(25, int(data.get('pop_size', 5))))

        w_view = float(data.get('w_view', 1.0))
        w_cart = float(data.get('w_cart', 3.0))
        w_purchase = float(data.get('w_purchase', 5.0))

        initial_behavior_weights = {
            "w_view": w_view,
            "w_cart": w_cart,
            "w_purchase": w_purchase
        }

        half_iter = max(2, iterations // 2)
        rem_iter = max(2, iterations - half_iter)

        result = recommendation_service_instance.train_koa_coa_weights(
            num_planets=pop_size,
            num_coatis=pop_size,
            max_iter_koa=half_iter,
            max_iter_coa=rem_iter,
            initial_behavior_weights=initial_behavior_weights
        )

        summary = recommendation_service_instance.get_ai_metrics_summary()
        summary["message"] = f"Đã chạy tối ưu hóa KOA-COA ({iterations} vòng lặp, quần thể {pop_size}) thành công trong {result.get('runtime_ms', 0)} ms!"
        return jsonify(summary), 200

    except Exception as e:
        app.logger.error(f"Error in /api/retrain: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/optimize', methods=['POST'])
def run_optimization():
    try:
        data = request.get_json() or {}
        num_agents = int(data.get('num_agents', 15))
        iterations = int(data.get('iterations', 20))

        results = run_comparative_experiment(
            num_agents=num_agents,
            iterations=iterations,
            save_to_file=True,
        )

        best_p = results["best_parameters"]
        weights = {
            1: best_p.get("w_view", 1.0),
            2: best_p.get("w_cart", 3.0),
            3: best_p.get("w_purchase", 5.0),
            4: 1.0
        }
        recommendation_service_instance.train_model(weights=weights)

        return jsonify({
            "status": "success",
            "experiment": results,
            "message": f"Optimization experiment finished! Winner: {results['winner']} (Gain: +{results.get('fitness_gain_percentage', 0)}%)."
        }), 200
    except Exception as e:
        app.logger.error(f"Error running optimization: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recommend/explainable', methods=['POST'])
def recommend_explainable_api():
    try:
        data = request.get_json() or {}
        if 'UserId' not in data:
            return jsonify({"status": "error", "message": "Missing required field: UserId"}), 400

        user_id = int(data['UserId'])
        top_n = int(data.get('TopN', 5))

        recommendations = recommendation_service_instance.get_explainable_recommendations(user_id=user_id, top_n=top_n)

        return jsonify({
            "status": "success",
            "userId": user_id,
            "recommendationType": "Explainable Hybrid",
            "recommendedProducts": recommendations,
            "message": f"Successfully retrieved top {len(recommendations)} explainable recommendations."
        }), 200
    except Exception as e:
        app.logger.error(f"Error in Explainable recommendation: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/recommend/session', methods=['POST'])
def recommend_session_api():
    try:
        data = request.get_json() or {}
        session_interactions = data.get('sessionInteractions', [])
        user_id = data.get('UserId', None)
        if user_id is not None:
            user_id = int(user_id)
        top_n = int(data.get('TopN', 5))

        res = recommendation_service_instance.get_session_recommendations(
            session_interactions=session_interactions,
            user_id=user_id,
            top_n=top_n
        )

        return jsonify({
            "status": "success",
            "userId": user_id,
            "recommendationType": res.get("recommendationType"),
            "recommendedProducts": res.get("recommendedProducts", []),
            "message": "Successfully retrieved session recommendations."
        }), 200
    except Exception as e:
        app.logger.error(f"Error in Session recommendation: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/analytics/track', methods=['POST'])
def track_analytics_api():
    try:
        data = request.get_json() or {}
        event_type = data.get('eventType')
        if not event_type:
            return jsonify({"status": "error", "message": "Missing required field: eventType"}), 400

        user_id = data.get('userId')
        product_id = data.get('productId')
        rec_type = data.get('recommendationType', 'Hybrid')
        session_id = data.get('sessionId')

        success = recommendation_service_instance.track_analytics_event(
            event_type=event_type,
            user_id=user_id,
            product_id=product_id,
            recommendation_type=rec_type,
            session_id=session_id
        )

        return jsonify({
            "status": "success" if success else "error",
            "message": "Event tracked successfully" if success else "Failed to track event"
        }), 200 if success else 500
    except Exception as e:
        app.logger.error(f"Error tracking analytics event: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/analytics/dashboard', methods=['GET'])
def get_analytics_dashboard_api():
    try:
        metrics = recommendation_service_instance.get_analytics_dashboard()
        return jsonify({"status": "success", "metrics": metrics}), 200
    except Exception as e:
        app.logger.error(f"Error loading analytics dashboard: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/search/smart', methods=['POST'])
def smart_search_api():
    try:
        data = request.get_json() or {}
        query = data.get('query', '')
        top_n = int(data.get('topN', 10))

        if not query:
            return jsonify({"status": "error", "message": "Missing required field: query"}), 400

        result = recommendation_service_instance.smart_search(query=query, top_n=top_n)

        return jsonify({
            "status": "success",
            "query": query,
            "parsedQuery": result.get("parsedQuery"),
            "products": result.get("products", [])
        }), 200
    except Exception as e:
        app.logger.error(f"Error in Smart Search: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/chatbot/chat', methods=['POST'])
def chatbot_chat_api():
    try:
        data = request.get_json() or {}
        message = data.get('message', '')
        user_id = data.get('userId', None)
        if user_id is not None:
            user_id = int(user_id)

        if not message:
            return jsonify({"status": "error", "message": "Missing required field: message"}), 400

        response = recommendation_service_instance.process_chatbot_message(message=message, user_id=user_id)

        return jsonify({
            "status": "success",
            "intent": response.get("intent"),
            "reply": response.get("reply"),
            "products": response.get("products", [])
        }), 200
    except Exception as e:
        app.logger.error(f"Error in Chatbot endpoint: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    print("Pre-loading converged KOA-COA weights & In-Memory Matrix Cache...")
    recommendation_service_instance.train_model()
    print("AI Engine ready (< 50ms latency)! Starting Flask server...")

    app.run(host='0.0.0.0', port=Config.PORT, debug=Config.DEBUG)
