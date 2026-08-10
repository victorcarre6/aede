# spotdl-web

A self-hosted web interface for [spotDL](https://github.com/spotDL/spotify-downloader), built with FastAPI and React.

This project aim to help independant musician downloading their music on other devices

## Features

- Search for Spotify track, album, playlist, and artist links.
- Select tracks and follow download progress through a live queue.
- Browse, search, sort, stream, and play downloaded music.
- View download, format, artist, and genre statistics.
- Configure formats, bitrate, providers, lyrics, filenames, concurrency, and overwrite behavior from the web UI.

## Initial configuration

Create the local configuration file before starting the application:

```bash
cp .env.example .env
```

Available variables:

| Variable | Default | Purpose |
| --- | --- | --- |
| `HOST_PORT` | `1902` | Port used by the web interface. |
| `MUSIC_DIR` | `./data/music` | Host directory where music is saved. |
| `CONFIG_DIR` | `./data/config` | Host directory containing optional configuration files. |
| `THREADS` | `4` | Maximum concurrent downloads. |

For deployments, set `MUSIC_DIR` to a persistent directory with enough free space. If YouTube requires authentication, export a Netscape-format `cookies.txt` from your browser and place it in `CONFIG_DIR`. The file is mounted read-only and excluded from Git.

## Run with Docker

```bash
docker compose up -d --build
```

Open [http://localhost:1902](http://localhost:1902), or use the port configured in `.env`. Download settings can then be adjusted from the Settings tab.

## Development

```bash
# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend, in another terminal
cd frontend
npm install
npm run dev
```

Local development requires `ffmpeg`. The Docker image includes it.

Use this project only for content you are authorized to download.
