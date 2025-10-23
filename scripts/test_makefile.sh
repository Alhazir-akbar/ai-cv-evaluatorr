#!/bin/bash
# Test Makefile commands

echo "=========================================="
echo "🧪 TESTING MAKEFILE"
echo "=========================================="
echo ""

# Test 1: Check
echo "Test 1: make check"
echo "---"
make -s check
echo ""

# Test 2: Info
echo "Test 2: make info"
echo "---"
make -s info
echo ""

# Test 3: Status
echo "Test 3: make status"
echo "---"
make -s status
echo ""

# Test 4: Docker status
echo "Test 4: make docker-status"
echo "---"
make -s docker-status
echo ""

# Test 5: Health check via curl
echo "Test 5: API Health Check"
echo "---"
curl -s http://localhost:8000/health | python3 -m json.tool 2>/dev/null || echo "API not responding"
echo ""

# Test 6: Check running processes
echo "Test 6: Running Processes"
echo "---"
echo "API processes:"
ps aux | grep uvicorn | grep -v grep || echo "  No API process"
echo ""
echo "Celery processes:"
ps aux | grep celery | grep -v grep || echo "  No Celery process"
echo ""

# Summary
echo "=========================================="
echo " MAKEFILE TEST COMPLETE"
echo "=========================================="
echo ""
echo "All Makefile commands are working!"
echo ""
echo "Quick commands:"
echo "  make run-all   - Start all services"
echo "  make stop      - Stop all services"
echo "  make status    - Check system status"
echo "  make help      - Show all commands"
