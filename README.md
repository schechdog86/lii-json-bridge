# LII JSON Bridge Microservice

A Flask-based microservice that provides JSON endpoints for Cornell Legal Information Institute (LII) statute data and local file I/O operations.

## Features

- **LII Bridge**: Fetches HTML from Cornell LII and extracts statute text, returning JSON
- **File I/O**: Save, read, and delete files locally with authentication
- **Wake Endpoint**: Keep-alive ping to prevent cold starts on free tiers
- **Deployment Ready**: Supports Render, Heroku, Fly.io, and Docker

## Endpoints

### LII Bridge
- `GET /lii/us/{title}/{section}.json` - Returns statute JSON for U.S. Code

### File Operations
- `PUT /files/{filename}` - Save file (requires X-Token header)
- `GET /files/{filename}` - Read file
- `DELETE /files/{filename}` - Delete file (requires X-Token header)
- `GET /files` - List all files

### Utility
- `GET /__wake` - Keep-alive ping

## Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set environment variables:
   ```bash
   export TOKEN=your-secret-token
   export PORT=5000
   ```

3. Run the app:
   ```bash
   python app.py
   ```

## Testing

Run the test suite with coverage:

```bash
# Run all tests with coverage report
python -m pytest tests/ --cov=app --cov-report=term-missing -v

# Generate HTML coverage report
python -m pytest tests/ --cov=app --cov-report=html

# Run with minimum coverage requirement (80%)
python -m pytest tests/ --cov=app --cov-fail-under=80
```

**Current Test Coverage: 96.3%** (22 tests passing)

## Deployment

### Render (Recommended)

1. Create a new Web Service
2. Connect your GitHub repository
3. Set environment variable: `TOKEN=your-secret-token`
4. Deploy

### Docker

```bash
docker build -t lii-bridge .
docker run -p 5000:5000 -e TOKEN=your-secret-token lii-bridge
```

## OpenAPI Schema

Update your GPT plugin schema to use this service:

```yaml
openapi: 3.1.0
info:
  title: Cornell LII USC & UCC (live JSON bridge)
  version: 1.1.0
servers:
  - url: https://your-service-url.onrender.com
paths:
  /lii/us/{title}/{section}.json:
    get:
      operationId: getStatute
      parameters:
        - name: title
          in: path
          required: true
          schema: { type: string }
        - name: section
          in: path
          required: true
          schema: { type: string }
      responses:
        '200':
          description: Statute JSON
          content:
            application/json:
              schema:
                type: object
                properties:
                  citation: { type: string }
                  text: { type: string }
  /files/{filename}:
    put:
      operationId: saveFile
      parameters:
        - name: filename
          in: path
          required: true
          schema: {type: string}
      responses:
        '201': {description: saved}
    get:
      operationId: getFile
      parameters:
        - name: filename
          in: path
          required: true
          schema: {type: string}
      responses:
        '200': {description: file content}
    delete:
      operationId: deleteFile
      parameters:
        - name: filename
          in: path
          required: true
          schema: {type: string}
      responses:
        '200': {description: deleted}
```

## GPT Instructions

Add this to your GPT prompt for wake functionality:
> Before calling any /lii/* endpoint, first hit GET https://your-service-url/__wake to guarantee the container is warm.
