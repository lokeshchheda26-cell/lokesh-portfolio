# Inventory and Order API

A Java 17 REST API built with Spring Boot for product creation, stock adjustments, and order placement. It uses Spring Data JPA with an H2 in-memory database for zero-setup local development.

## Tech Stack
- Java 17
- Spring Boot 3.4.2
- Spring Data JPA / Hibernate
- H2 Database
- Maven
- Jakarta Bean Validation

## Features
- Product creation with SKU, name, unit price, and initial quantity.
- Validation of required fields, SKU/name length, positive prices, and non-negative stock.
- Duplicate SKU rejection with `409 Conflict`.
- Product lookup and listing.
- Stock increases and reductions with quantity validation.
- Order placement with multiple product lines.
- Missing-product validation with `404 Not Found`.
- Insufficient-stock validation with `409 Conflict`.
- Stock checks happen before deductions, and order deductions run in a database transaction.

> **Demo scope:** H2 is an in-memory database, so data resets when the application stops. Orders are returned in the API response but are not persisted as order records. Authentication, payment processing, and order idempotency are not implemented.

## API Endpoints

Base URL: `http://localhost:8080`

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/products` | Create a product |
| GET | `/api/products` | List all products |
| GET | `/api/products/{id}` | Get a product by ID |
| POST | `/api/products/{id}/stock` | Increase stock |
| POST | `/api/products/{id}/stock/reduce` | Reduce stock |
| POST | `/api/orders` | Place an order and deduct stock |

## Run

Prerequisites: Java 17 and Maven.

```bash
cd inventory-api
mvn spring-boot:run
```

The API starts at `http://localhost:8080`. The H2 console is enabled at `http://localhost:8080/h2-console`.
