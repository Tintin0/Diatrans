#!/bin/bash
# DiaTrans Start Script - Startet Backend und Frontend gleichzeitig

set -e

# Farben
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}🚀 DiaTrans Start${NC}"
echo ""

# Prüfen ob .env existiert
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  .env Datei nicht gefunden!${NC}"
    echo "Kopiere .env.example nach .env..."
    cp .env.example .env
    echo -e "${RED}Bitte trage deinen HF_TOKEN in .env ein und starte erneut.${NC}"
    echo ""
    echo "  1. Gehe zu: https://huggingface.co/settings/tokens"
    echo "  2. Erstelle einen Token mit 'Read' permissions"
    echo "  3. Akzeptiere die Nutzungsbedingungen für:"
    echo "     - https://huggingface.co/pyannote/speaker-diarization-3.1"
    echo "     - https://huggingface.co/pyannote/segmentation-3.0"
    echo "  4. Trage den Token in .env ein: HF_TOKEN=hf_..."
    exit 1
fi

# Prüfen ob venv existiert
if [ ! -d .venv ]; then
    echo -e "${YELLOW}Erstelle virtuelle Umgebung...${NC}"
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
else
    source .venv/bin/activate
fi

# Prüfen ob node_modules existiert
if [ ! -d frontend/node_modules ]; then
    echo -e "${YELLOW}Installiere Frontend Dependencies...${NC}"
    cd frontend
    npm install
    cd ..
fi

echo ""
echo -e "${GREEN}Starte Backend und Frontend...${NC}"
echo ""

# Backend im Hintergrund starten
.venv/bin/python -m backend.api.main &
BACKEND_PID=$!
echo -e "${GREEN}✓ Backend läuft (PID: $BACKEND_PID)${NC}"

# Etwas warten für Backend
sleep 2

# Frontend im Hintergrund starten
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..
echo -e "${GREEN}✓ Frontend läuft (PID: $FRONTEND_PID)${NC}"

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}DiaTrans ist bereit!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo -e "  Frontend:  ${GREEN}http://localhost:5173${NC}"
echo -e "  API:       ${GREEN}http://localhost:8000${NC}"
echo -e "  API Docs:  ${GREEN}http://localhost:8000/docs${NC}"
echo ""
echo -e "${YELLOW}Drücke Ctrl+C zum Beenden${NC}"
echo ""

# Warte auf Interrupt
trap "echo ''; echo 'Beende...'; kill $BACKEND_PID $FRONTEND_PID; exit" INT

wait
