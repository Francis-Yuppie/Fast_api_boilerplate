### migrations

## Intializw migrations
alembic init app/db/migrations
Initialize Alembic (only once)


## Generate migration script from SQLAlchemy models
alembic revision --autogenerate -m "create users table"

## Apply migration to the database (creates tables)
alembic upgrade head

## Roll back last migration (optional)
alembic downgrade -1


