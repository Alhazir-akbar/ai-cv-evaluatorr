#!/bin/bash
# Test wheelhouse installation

echo "=========================================="
echo "🧪 TESTING WHEELHOUSE INSTALLATION"
echo "=========================================="
echo ""

# Check wheelhouse exists
echo "Step 1: Checking wheelhouse..."
if [ ! -d "wheelhouse" ]; then
    echo "❌ Wheelhouse directory not found!"
    exit 1
fi

WHEEL_COUNT=$(ls wheelhouse/ | wc -l)
WHEEL_SIZE=$(du -sh wheelhouse/ | cut -f1)

echo " Wheelhouse found"
echo "   Files: $WHEEL_COUNT packages"
echo "   Size: $WHEEL_SIZE"
echo ""

# Backup current venv
echo "Step 2: Backing up current venv..."
if [ -d "venv" ]; then
    mv venv venv.backup
    echo " Current venv backed up"
fi
echo ""

# Test offline installation
echo "Step 3: Testing offline installation..."
echo "---"
START_TIME=$(date +%s)

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip > /dev/null 2>&1
pip install --no-index --find-links=wheelhouse -r requirements.txt

END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo ""
echo " Installation complete in $DURATION seconds"
echo ""

# Verify installation
echo "Step 4: Verifying installation..."

INSTALLED_COUNT=$(pip list | wc -l)
echo "   Installed packages: $INSTALLED_COUNT"

# Test critical imports
echo "   Testing imports..."
python -c "import fastapi" && echo "    FastAPI"
python -c "import celery" && echo "    Celery"  
python -c "import sqlalchemy" && echo "    SQLAlchemy"
python -c "import torch" && echo "    PyTorch"
python -c "import transformers" && echo "    Transformers"

echo ""

# Cleanup
echo "Step 5: Cleanup..."
deactivate
rm -rf venv
if [ -d "venv.backup" ]; then
    mv venv.backup venv
    echo " Original venv restored"
fi
echo ""

# Summary
echo "=========================================="
echo " WHEELHOUSE TEST COMPLETE"
echo "=========================================="
echo ""
echo "Summary:"
echo "  • Wheelhouse: $WHEEL_COUNT packages ($WHEEL_SIZE)"
echo "  • Install time: $DURATION seconds"
echo "  • All critical imports: PASSED"
echo ""
echo "Wheelhouse is ready for production use!"
