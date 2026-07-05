# Discovery and Extraction Guide

Use this guide when applying `secure-coding-knowledge-base` and the repository
architecture or technology inventory is not already clear.

## Architecture Signals

Classify the project from concrete files and boundaries:

- Monolith: one deployable application, shared runtime, shared database access.
- Microservices: multiple independently deployable services, service manifests,
  separate Dockerfiles, API clients between services, service discovery, or
  separate databases.
- Modular monolith: one deployable application with strong internal modules,
  bounded contexts, or package-level boundaries.
- Event-driven: message brokers, topics, consumers, producers, event schemas,
  outbox/inbox patterns, Kafka, RabbitMQ, SNS/SQS, NATS, or pub/sub.
- Serverless: Lambda, Cloud Functions, Azure Functions, serverless framework,
  SAM, CDK serverless constructs, function handlers.
- Hexagonal, clean, onion, or layered: adapters, ports, use cases, domain,
  application, infrastructure, controllers, repositories, services.
- CQRS or DDD: commands, queries, handlers, aggregates, value objects, domain
  events, bounded contexts.
- MVC or MVVM: controllers/models/views, view models, templates, route/action
  conventions.
- Feature-based: top-level features or domains containing local components,
  routes, services, tests, and state.

When uncertain, record the dominant observed pattern and the evidence.

## Technology Detection

Inspect manifests, lockfiles, and config before reading code deeply:

- JavaScript/TypeScript: `package.json`, lockfiles, `tsconfig.json`, Vite,
  Next, React, Angular, Vue, Svelte, Express, NestJS, Fastify.
- Go: `go.mod`, `go.sum`, Gin, Fiber, Echo, chi, sql drivers, GORM.
- Rust: `Cargo.toml`, `Cargo.lock`, Actix, Rocket, Axum, Diesel, SQLx.
- Python: `pyproject.toml`, `requirements.txt`, `poetry.lock`, Django, Flask,
  FastAPI, SQLAlchemy.
- Java/Kotlin: `pom.xml`, `build.gradle`, Spring Boot, Micronaut, Quarkus.
- C#: `.csproj`, `.sln`, ASP.NET, Entity Framework.
- PHP: `composer.json`, Laravel, Symfony.
- Ruby: `Gemfile`, Rails, Sinatra.
- Mobile: Gradle Android, iOS project files, React Native, Flutter.
- ORM/database: Prisma, TypeORM, Sequelize, Hibernate, EF, SQLAlchemy, GORM,
  PostgreSQL, MySQL, MongoDB, Redis.
- Authentication/authorization: Auth0, Keycloak, Clerk, Supabase Auth,
  Firebase Auth, OAuth2, OpenID Connect, RBAC, ABAC, policy libraries.
- Payments: Stripe, PayPal, Mercado Pago, Adyen.
- Messaging/queues/cache: Kafka, RabbitMQ, NATS, SQS, Pub/Sub, Celery, BullMQ,
  Redis.
- Cloud/container/IaC/CI: AWS, Azure, Google Cloud, Docker, Compose,
  Kubernetes, Helm, Terraform, Pulumi, GitHub Actions, GitLab CI, Jenkins.
- Testing: Jest, Vitest, Playwright, Cypress, pytest, JUnit, Go test, cargo
  test, xUnit, PHPUnit, RSpec.

## Extraction Topics

For each relevant technology, extract official guidance for these categories.
Do not invent guidance not present in sources; if a topic is absent, mark the
entry as partial or lower confidence.

Architecture:

- Recommended project structure, folder organization, dependency injection,
  layer separation, modularity, scalability, and versioning.

Security:

- Authentication, authorization, RBAC, ABAC, JWT, session management, CSRF,
  CORS, XSS, SSRF, SQL injection, NoSQL injection, command injection, path
  traversal, XXE, SSTI, prototype pollution, deserialization, secrets
  management, password hashing, credential storage, cookie configuration,
  secure headers, TLS, certificate validation, rate limiting, brute-force
  mitigation, bot mitigation, replay attack prevention, input validation,
  output encoding, file upload validation, logging, auditing, monitoring,
  error handling, data encryption, PII handling, GDPR, PCI DSS, secure payment
  processing, webhook validation, API signing, idempotency, tokenization,
  payment token handling, key rotation, least privilege, dependency
  management, supply chain protection, and secure defaults.

Performance:

- Caching, pagination, streaming, batch processing, database indexing,
  connection pooling, compression, memory management, concurrency, and async
  operations.

API construction:

- REST, GraphQL, gRPC, versioning, error responses, HTTP status codes,
  pagination, filtering, sorting, validation, OpenAPI, Swagger,
  authentication, authorization, idempotency, retries, rate limiting, timeouts,
  and circuit breakers.

## Source Quality

Use official sources whenever possible:

- Official framework documentation.
- Official language documentation.
- Official SDK and API documentation.
- Vendor security guides and knowledge bases.
- RFC specifications.
- OWASP documentation.
- CNCF documentation.

Use community blogs only as supplemental context when official documentation
does not cover the subject, and mark confidence no higher than `medium` unless
validated by official behavior or source code.
