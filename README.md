# HeidelTime Timeline Extractor

A minimalist web application for extracting temporal expressions from text and generating interactive timelines using HeidelTime and AI enhancement.

![License](https://img.shields.io/badge/license-MIT-black)
![Python](https://img.shields.io/badge/python-3.8+-black)
![Flask](https://img.shields.io/badge/flask-2.3+-black)

## Features

- **Temporal Expression Extraction**: Powered by HeidelTime (Java-based temporal tagger)
- **Multiple Input Sources**: URLs, direct text input, or file upload
- **AI Enhancement**: Optional GPT enhancement for better context understanding
- **Interactive Timeline**: Beautiful timeline visualization with TimelineJS
- **Minimalist UI**: Clean black and white interface inspired by shadcn/ui
- **Database Storage**: SQLite for persistent storage of sources and timelines

## Demo

![Screenshot](screenshot.png)

## Installation

### Prerequisites

- Python 3.8+
- Java 8+ (for HeidelTime)
- HeidelTime JAR compiled (see setup instructions)

### Quick Start

1. Clone the repository:
```bash
git clone https://github.com/yourusername/heideltime-timeline-app.git
cd heideltime-timeline-app
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Configure HeidelTime path in `app.py`:
```python
HEIDELTIME_DIR = Path("/path/to/heideltime")
```

4. (Optional) Set OpenAI API key for AI enhancement:
```bash
export OPENAI_API_KEY="your-api-key"
```

5. Run the application:
```bash
python app.py
```

6. Open browser at `http://localhost:5001`

## Usage

### Extract from URL
1. Paste article URL
2. Click "Extract from URL"
3. View extracted timeline

### Extract from Text
1. Enter optional title
2. Paste or type text
3. Click "Extract from Text"

### Extract from File
1. Upload TXT, MD, or PDF file
2. Click "Extract from File"

## Architecture

```
├── app.py                 # Flask application
├── templates/
│   ├── index_minimal.html # Main interface
│   └── timeline.html      # Timeline viewer
├── heideltime_system.py   # HeidelTime integration
├── requirements.txt       # Python dependencies
└── README.md
```

## API Endpoints

- `GET /` - Main interface
- `GET /api/sources` - List all sources
- `POST /api/sources` - Add new source
- `POST /api/extract/<id>` - Extract timeline from source
- `GET /api/timeline/<id>` - Get timeline data
- `GET /view/<id>` - View timeline

## Configuration

### HeidelTime Setup

HeidelTime requires compilation from source. Update paths in `app.py`:

```python
HEIDELTIME_DIR = Path("/path/to/heideltime-maven/heideltime")
HEIDELTIME_JAR = HEIDELTIME_DIR / "target" / "de.unihd.dbs.heideltime.standalone.jar"
HEIDELTIME_CONFIG = HEIDELTIME_DIR / "conf" / "config.props"
```

### AI Enhancement

To enable AI enhancement, set your OpenAI API key:

```bash
export OPENAI_API_KEY="sk-..."
```

## Technologies

- **Backend**: Flask (Python)
- **Temporal Extraction**: HeidelTime (Java)
- **AI**: OpenAI GPT-3.5 (optional)
- **Frontend**: Tailwind CSS, Vanilla JS
- **Database**: SQLite
- **Visualization**: TimelineJS

## Development

### Running in Development Mode

```bash
python app.py  # Debug mode enabled by default
```

### Building HeidelTime

```bash
cd heideltime
mvn clean package -DskipTests
```

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [HeidelTime](https://github.com/HeidelTime/heideltime) - Temporal expression extraction
- [TimelineJS](https://timeline.knightlab.com/) - Timeline visualization
- [Tailwind CSS](https://tailwindcss.com/) - Styling
- Inspired by [shadcn/ui](https://ui.shadcn.com/) design principles

## Author

Your Name - [@yourusername](https://github.com/yourusername)

## Support

For support, email your.email@example.com or open an issue.