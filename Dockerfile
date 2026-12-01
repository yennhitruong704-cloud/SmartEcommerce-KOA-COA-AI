FROM mcr.microsoft.com/dotnet/sdk:8.0 AS build
WORKDIR /src

COPY SmartEcommerce/SmartEcommerce.csproj SmartEcommerce/
RUN dotnet restore SmartEcommerce/SmartEcommerce.csproj

COPY SmartEcommerce/ SmartEcommerce/
RUN dotnet publish SmartEcommerce/SmartEcommerce.csproj -c Release -o /app/publish --no-restore

FROM mcr.microsoft.com/dotnet/aspnet:8.0 AS runtime
WORKDIR /app

ENV ASPNETCORE_ENVIRONMENT=Production
ENV DB_PROVIDER=Sqlite
ENV SQLITE_PATH=/app/smartecommerce_cloud.db
ENV PORT=10000

COPY --from=build /app/publish .

EXPOSE 10000
ENTRYPOINT ["dotnet", "SmartEcommerce.dll"]
