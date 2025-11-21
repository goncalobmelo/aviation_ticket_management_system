# Aviation Ticket Management System

A comprehensive database system for aviation ticket management, featuring RESTful API, complex integrity constraints, and OLAP analytics.

## Overview

- **Context:** Academic project for Databases course  
- **Duration:** April - June 2025
- **Team Size:** Team of 3
- **Role:** Team member - contributed to all components

Developed to simulate a real-world airline reservation system handling complex booking 
operations, seat assignments, and sales transactions. The system enforces strict data 
integrity constraints and provides analytical insights for business decision-making 
through OLAP queries on flight performance and passenger patterns.

## Technologies Used

- **Database:** PostgreSQL with psycopg3 (connection pooling)
- **Backend:** Python, Flask
- **Database Driver:** Psycopg3
- **API Rate Limiting:** Flask-Limiter with Redis for rate limiting
- **Deployment:** Docker, Gunicorn (WSGI server)
- **Languages:** SQL, Python
- **Tools:** Docker, Jupyter Notebook, Bruno (API testing)
- **APIs:** RESTful architecture, JSON responses

## Key Features

### 1. Flight Reservation System
- Complete ticket booking and seat assignment workflow
- 30,000+ transactions across 10+ European airports
- Multi-class seating (first and economy)

### 2. Database Integrity & Security
- Trigger-based constraints preventing overbooking and invalid assignments
- SQL injection prevention and transaction management
- Rate-limited API with Redis integration

### 3. Business Analytics
- OLAP queries for route optimization and fleet management
- Materialized views with performance indexing
- Multi-dimensional drill-down analysis (time × location)

## System Architecture
```
Client (Bruno/HTTP) → Flask API → PostgreSQL Database
                         ↓
                   Gunicorn (WSGI Server)
                         ↓
                   Docker Container
```

**Components:**
- **Flask REST API:** Handles HTTP requests, business logic, and database transactions
- **PostgreSQL Database:** Stores all flight, booking, and passenger data with triggers
- **Redis:** Rate limiting for API endpoints
- **Gunicorn:** Production WSGI server
- **Docker:** Containerized deployment environment

**Database Schema:**

**Core Tables:**
- `aeroporto` - Airport information (code, name, city, country)
- `aviao` - Aircraft fleet (serial number, model)
- `assento` - Seat configuration per aircraft (seat number, class)
- `voo` - Flight schedules (departure/arrival times and airports)
- `venda` - Sales transactions (reservation code, customer, timestamp)
- `bilhete` - Individual tickets (passenger, flight, seat assignment, price)

**Key Design Decisions:**
- Normalized schema following 3NF principles
- Composite foreign keys for seat assignments (lugar, no_serie)
- Unique constraints preventing double-booking and scheduling conflicts
- Check constraints for data validation (airport codes, date logic)

**API Endpoints:**

**Query Endpoints:**
- `GET /` - Retrieve all airports with names and cities
- `GET /voos/<partida>/` - List upcoming flights from specified airport (next 12 hours)
- `GET /voos/<partida>/<chegada>/` - Search available flights between two airports (next 3 flights with seats)

**Transaction Endpoints:**
- `POST /compra/<voo>/` - Create ticket purchase (accepts: customer NIF, list of passengers with classes)
- `POST /checkin/<bilhete>/` - Assign seat to ticket automatically based on class availability

**Security Features:**
- Parameterized queries preventing SQL injection
- Transaction rollback on errors
- Rate limiting via Flask-Limiter + Redis

## Technical Highlights

### Challenge 1: Large-Scale Data Generation with Constraint Compliance
**Problem:** Generate 30,000+ realistic tickets across 10,000+ sales while satisfying multiple integrity constraints (capacity limits, class matching, temporal ordering)  
**Solution:** Developed an automated data generation script creating consistent European flight networks with realistic scheduling patterns, and proper aircraft configurations
**Result:** Successfully populated database with no constraint violations, enabling comprehensive system testing

### Challenge 2: Multi-Dimensional OLAP Analytics
**Problem:** Analyze route demand, fleet utilization, and revenue patterns across time and geography for business decision-making  
**Solution:** Implemented 4 complex SQL queries using window functions, aggregations, and temporal/spatial drill-downs on materialized views
**Result:** Delivered actionable insights including route occupancy analysis, fleet coverage patterns, multi-dimensional revenue breakdowns, and weekly passenger class trends

### Challenge 3: Query Performance Optimization
**Problem:** Complex OLAP queries with multi-dimensional aggregations needed optimization for production readiness  
**Solution:** Designed 4 strategic indexes including composite indexes for grouped operations and index-only scans; validated effectiveness using EXPLAIN ANALYZE  
**Result:** Up to 46% execution time improvement on passenger pattern analysis; demonstrated understanding of index trade-offs in small vs large datasets

## Results & Achievements

- **Data Scale:** 30,000+ tickets, 10,000+ sales, 10+ airports, 7 months of operations
- **Data Quality:** 100% constraint compliance on first load with realistic flight patterns
- **Analytics Delivered:** Route demand analysis, fleet coverage patterns, multi-dimensional revenue reports, weekly passenger trends
- **System Enablement:** Dataset supported full API testing, trigger validation, and performance optimization
- **Technical Growth:** Mastered complex SQL queries, OLAP operations, and large-scale data generation techniques

## Project Structure
```
project/
├── app/                   # Flask REST API application
│   ├── app.py             # Main API endpoints
│   ├── requirements.txt   # Python dependencies
│   ├── Dockerfile         # Container configuration
│   └── [other modules]    # Additional application files
├── data/                  # Database population
│   ├── *.csv              # Data files (airports, flights, tickets, etc.)
│   └── populate.sql       # SQL commands for data loading
├── aviacao.sql            # Database schema creation script
├── E2-report.ipynb        # Jupyter notebook with queries and analysis
└── README.md              # Project documentation
```

## Setup & Installation

**Prerequisites:** PostgreSQL, Python 3.8+, Docker, Redis

**Quick Overview:**
1. Create database from `aviacao.sql` schema
2. Populate data using `data/populate.sql` and CSV files
3. Install Python dependencies from `app/requirements.txt`
4. Deploy using Docker (see `app/Dockerfile`)

**Note:** Project configured for Docker deployment with PostgreSQL and Redis integration.

## Performance Optimization

**Index Strategy:**
Created 4 strategic indexes on the materialized view to optimize analytical queries:

1. **hora_partida_index** - B-tree index for temporal filtering (O(log n) vs O(n))
2. **par_pais_cidade_index** - Composite index optimizing grouped route analysis
3. **data_index** - Composite temporal index (year, month, day) for time-series queries
4. **passageiro_index** - Composite index enabling index-only scans for passenger pattern analysis

**Performance Results (via EXPLAIN ANALYZE):**
- Query 2 (fleet coverage): **6.2% improvement** in execution time (0.816ms → 0.765ms)
- Query 4 (passenger patterns): **46% improvement** in execution time (1.704ms → 0.921ms)
- Achieved index-only scan optimization for multi-dimensional queries

**Key Insight:** Some indexes showed no benefit on small datasets due to sequential scan efficiency, but design validates for production-scale data (millions of records).

## Skills Demonstrated

- **SQL & Database:** PostgreSQL, complex OLAP queries, indexing, materialized views, triggers, transactions
- **Backend Development:** Flask REST API, parameterized queries, connection pooling, rate limiting (Redis)
- **Data Engineering:** Large-scale data generation (30K+ records), ETL, constraint validation
- **Performance Optimization:** Strategic indexing, EXPLAIN ANALYZE, concurrency control
- **Security:** SQL injection prevention, transaction rollback, API rate limiting
- **DevOps:** Docker containerization, environment configuration, API testing
- **Analytics:** Multi-dimensional analysis, business intelligence, pattern discovery
- **Collaboration:** Git version control, team development, code documentation

## Lessons Learned

- Large-scale data generation requires upfront validation to prevent constraint violations
- Index performance is highly context-dependent based on dataset size
- Concurrency control (locking mechanisms) is critical for preventing race conditions in transactional systems
- Security practices (parameterized queries, transactions) must be designed in from the start
- Effective error handling and rollback strategies are essential for data integrity
- Analytical queries require translating business questions into technical SQL implementations
- Database projects need strong team communication around schemas, constraints, and API contracts

## Contact

**Gonçalo Melo**  
goncalo.b.melo@gmail.com | [github.com/goncalobmelo](https://github.com/goncalobmelo)
---

*This project was developed as part of CSE/Databases at Instituto Superior Técnico, 2025.*
