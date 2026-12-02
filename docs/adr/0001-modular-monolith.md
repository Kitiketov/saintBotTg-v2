# Modular monolith

Status: Proposed

Backend uses Clean Architecture with explicit punq DI, SQLAlchemy repositories and UoW. Bot and Mini App share HTTP API; worker runs independently from the same backend image. Extract services only for measured operational or ownership needs.
