FROM python:3.12-alpine
WORKDIR /app
COPY . .
RUN adduser -D ledger
USER ledger
ENTRYPOINT ["python", "-m", "verityledger.cli"]
