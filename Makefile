.PHONY: setup install start-python start-cli test-python test-go test-all clean

setup:
	go mod tidy
	pip install -r requirements.txt
	chmod +x mcp_server.py

install: setup

start-python:
	python3 mcp_server.py &

start-cli:
	go run cmd/cli.go

test-python:
	curl -s http://localhost:8081/health
	curl -s -X POST http://localhost:8081/mcp -H "Content-Type: application/json" -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'

test-go:
	curl -s http://localhost:8080/health
	curl -s -X POST http://localhost:8080/query -H "Content-Type: application/json" -d '{"query": "test"}'
	curl -s http://localhost:8080/tools

test-all: test-python test-go

clean:
	pkill -f mcp_server.py || true
	pkill -f "go run" || true

run:
	make start-python
	sleep 2
	make start-cli

stop:
	make clean
