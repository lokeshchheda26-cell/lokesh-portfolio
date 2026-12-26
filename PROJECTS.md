# Featured Projects

This repository contains two independently runnable backend API projects. The E-Mart application is maintained in its own repository.

## Inventory and Order API

**Stack:** Java 17, Spring Boot 3.4.2, Spring Data JPA, H2, Maven

A REST service for creating products, adjusting inventory, and placing orders. It validates product and order requests, rejects duplicate SKUs, checks stock availability, and performs order stock deductions transactionally.

**Source:** [inventory-api](./inventory-api)

## Sensor Telemetry API

**Stack:** Python 3.10+, SQLite, Python standard library

A lightweight service for ingesting timestamped sensor readings, configuring per-sensor metric thresholds, and producing deduplicated alerts. Includes an integration test for threshold alerts and reading retries.

**Source:** [sensor-telemetry-api](./sensor-telemetry-api)

## E-Mart Solution

**Stack:** Java, Spring Boot, Spring Data JPA, MySQL, React, Docker, JWT

A full-stack B2C e-commerce application covering account registration, product discovery, purchase workflows, discussion features, and invoice generation. Its source repository is currently private.

**Source:** [project-EMart](https://github.com/lokeshchheda26-cell/project-EMart)
