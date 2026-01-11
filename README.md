# DiaTrans

Lokale Transkriptions- und Sprecher-Diarisation-Pipeline mit MLX Whisper und Pyannote.

## Features

- **Lokale Verarbeitung**: Alle Daten bleiben auf deinem Rechner
- **Beste Qualität**: Whisper Large v3 Turbo + Pyannote Community 3.1
- **Apple Silicon Optimiert**: MLX Whisper nutzt die GPU für schnelle Transkription
- **Sprecher-Erkennung**: Automatische Zuordnung von Textsegmenten zu Sprechern
- **Interaktive UI**: Sprecher können umbenannt und bearbeitet werden
- **SQLite Speicherung**: Alle Transkriptionen werden lokal gespeichert

## Installation

### 1. Hugging Face Token einrichten

1. Erstelle ein Konto bei [Hugging Face](https://huggingface.co/join)
2. Erstelle ein [Access Token](https://huggingface.co/settings/tokens)
3. Akzeptiere die Nutzungsbedingungen für:
   - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
   - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)

### 2. Python-Umgebung einrichten

```bash
# Virtuelle Umgebung erstellen
python -m venv .venv
source .venv/bin/activate

# Abhängigkeiten installieren
pip install -r requirements.txt
```

### 3. Konfiguration

```bash
# .env Datei erstellen
cp .env.example .env

# Token eintragen
nano .env  # HF_TOKEN=dein_token_hier
```

### 4. Server starten

```bash
python -m backend.api.main
```

Der API läuft dann auf `http://localhost:8000`.

## API Endpoints

| Endpoint | Methode | Beschreibung |
|----------|---------|--------------|
| `/health` | GET | Health Check |
| `/api/transcribe` | POST | Audio-Datei hochladen und Transkription starten |
| `/api/tasks/{task_id}` | GET | Status eines Transkriptions-Tasks abfragen |
| `/api/transcriptions` | GET | Alle Transkriptionen auflisten |
| `/api/transcriptions/{id}` | GET | Einzelne Transkription abrufen |
| `/api/transcriptions/{id}/speakers/rename` | PUT | Sprecher umbenennen |
| `/api/transcriptions/{id}/export` | POST | Transkription exportieren (txt, srt, json, csv) |
| `/api/transcriptions/{id}/audio` | GET | Audio-Datei abrufen |
| `/api/transcriptions/{id}` | DELETE | Transkription löschen |

## Projektstruktur

```
diatrans/
├── backend/
│   ├── api/          # FastAPI Endpoints
│   ├── core/         # Konfiguration & Database
│   ├── models/       # SQLAlchemy & Pydantic Models
│   └── services/     # Business Logic (Transcription, Diarization, Alignment)
├── frontend/         # React UI (in Entwicklung)
├── data/             # SQLite Database
├── downloads/        # Hochgeladene Audio-Dateien
└── requirements.txt  # Python Dependencies
```

## Lizenz

MIT
