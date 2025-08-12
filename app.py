#!/usr/bin/env python3
"""
Timeline Extraction Web Application
Complete interface for source management and timeline extraction
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import json
import sqlite3
from datetime import datetime
from pathlib import Path
import hashlib
import requests
from bs4 import BeautifulSoup
import subprocess
import tempfile
import re
from typing import List, Dict, Any, Optional
from urllib.parse import urlparse
import openai

app = Flask(__name__)
app.config['SECRET_KEY'] = 'timeline-extraction-secret-key'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['DATABASE'] = 'timeline.db'

# Create necessary directories
Path('uploads').mkdir(exist_ok=True)
Path('timelines').mkdir(exist_ok=True)
Path('static').mkdir(exist_ok=True)

# HeidelTime configuration
HEIDELTIME_DIR = Path("/Users/darwinborges/deep-research-chat/heideltime-maven/heideltime")
HEIDELTIME_JAR = HEIDELTIME_DIR / "target" / "de.unihd.dbs.heideltime.standalone.jar"
HEIDELTIME_CONFIG = HEIDELTIME_DIR / "conf" / "config.props"
HEIDELTIME_DEPS = HEIDELTIME_DIR / "target" / "dependency"

class Database:
    """Database handler for sources and timelines"""
    
    @staticmethod
    def init_db():
        """Initialize database tables"""
        conn = sqlite3.connect(app.config['DATABASE'])
        c = conn.cursor()
        
        # Sources table
        c.execute('''CREATE TABLE IF NOT EXISTS sources
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      title TEXT NOT NULL,
                      type TEXT NOT NULL,
                      content TEXT,
                      url TEXT,
                      file_path TEXT,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                      extracted BOOLEAN DEFAULT 0)''')
        
        # Timelines table
        c.execute('''CREATE TABLE IF NOT EXISTS timelines
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      source_id INTEGER,
                      timeline_data TEXT,
                      expressions_count INTEGER,
                      ai_enhanced BOOLEAN DEFAULT 0,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                      FOREIGN KEY (source_id) REFERENCES sources (id))''')
        
        # Timeline events table
        c.execute('''CREATE TABLE IF NOT EXISTS events
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      timeline_id INTEGER,
                      date TEXT,
                      text TEXT,
                      context TEXT,
                      type TEXT,
                      confidence REAL,
                      FOREIGN KEY (timeline_id) REFERENCES timelines (id))''')
        
        conn.commit()
        conn.close()
    
    @staticmethod
    def add_source(title, source_type, content=None, url=None, file_path=None):
        """Add a new source"""
        conn = sqlite3.connect(app.config['DATABASE'])
        c = conn.cursor()
        c.execute('''INSERT INTO sources (title, type, content, url, file_path)
                     VALUES (?, ?, ?, ?, ?)''',
                  (title, source_type, content, url, file_path))
        source_id = c.lastrowid
        conn.commit()
        conn.close()
        return source_id
    
    @staticmethod
    def get_sources():
        """Get all sources"""
        conn = sqlite3.connect(app.config['DATABASE'])
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''SELECT * FROM sources ORDER BY created_at DESC''')
        sources = [dict(row) for row in c.fetchall()]
        conn.close()
        return sources
    
    @staticmethod
    def get_source(source_id):
        """Get a specific source"""
        conn = sqlite3.connect(app.config['DATABASE'])
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM sources WHERE id = ?', (source_id,))
        row = c.fetchone()
        source = dict(row) if row else None
        conn.close()
        return source
    
    @staticmethod
    def save_timeline(source_id, timeline_data, expressions_count, ai_enhanced=False):
        """Save timeline extraction results"""
        conn = sqlite3.connect(app.config['DATABASE'])
        c = conn.cursor()
        c.execute('''INSERT INTO timelines 
                     (source_id, timeline_data, expressions_count, ai_enhanced)
                     VALUES (?, ?, ?, ?)''',
                  (source_id, json.dumps(timeline_data), expressions_count, ai_enhanced))
        timeline_id = c.lastrowid
        
        # Save individual events
        for event in timeline_data.get('events', []):
            # Extract text from nested structure
            text_content = ''
            context_content = ''
            if isinstance(event.get('text'), dict):
                text_content = event['text'].get('headline', '')
                context_content = event['text'].get('text', '')
            else:
                text_content = str(event.get('text', ''))
                context_content = str(event.get('context', ''))
            
            c.execute('''INSERT INTO events 
                         (timeline_id, date, text, context, type, confidence)
                         VALUES (?, ?, ?, ?, ?, ?)''',
                      (timeline_id, 
                       json.dumps(event.get('start_date', event.get('date', {}))),
                       text_content,
                       context_content,
                       event.get('type', 'DATE'),
                       event.get('confidence', 1.0)))
        
        # Mark source as extracted
        c.execute('UPDATE sources SET extracted = 1 WHERE id = ?', (source_id,))
        
        conn.commit()
        conn.close()
        return timeline_id

class TimelineExtractor:
    """Enhanced timeline extraction with AI"""
    
    @staticmethod
    def extract_from_url(url):
        """Extract text content from URL"""
        try:
            response = requests.get(url, timeout=10)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            
            # Get title
            title = soup.find('title')
            title = title.text if title else urlparse(url).netloc
            
            return {'text': text, 'title': title}
        except Exception as e:
            return {'error': str(e)}
    
    @staticmethod
    def extract_with_heideltime(text, dct=None):
        """Extract temporal expressions using HeidelTime with context"""
        if dct is None:
            dct = datetime.now().strftime('%Y-%m-%d')
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp:
            tmp.write(text)
            input_file = tmp.name
        
        try:
            classpath = f"{HEIDELTIME_JAR}:{HEIDELTIME_DEPS}/*"
            
            cmd = [
                'java', '-cp', classpath,
                'de.unihd.dbs.heideltime.standalone.HeidelTimeStandalone',
                input_file,
                '-l', 'english',
                '-t', 'news',
                '-dct', dct,
                '-c', str(HEIDELTIME_CONFIG),
                '-pos', 'no'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(HEIDELTIME_DIR))
            output = result.stdout + result.stderr
            
            # Parse TIMEX3 tags with context
            temporal_expressions = []
            
            # First, get all TIMEX3 tags
            pattern = r'<TIMEX3([^>]*)>([^<]*)</TIMEX3>'
            
            for match in re.finditer(pattern, output):
                attrs_str = match.group(1)
                text_content = match.group(2)
                
                attrs = {}
                for attr_match in re.finditer(r'(\w+)="([^"]*)"', attrs_str):
                    attrs[attr_match.group(1)] = attr_match.group(2)
                
                # Find context around the date in original text
                context = TimelineExtractor.extract_context(text, text_content)
                
                # Extract event from context
                event_text = TimelineExtractor.extract_event_from_context(context, text_content)
                
                temporal_expressions.append({
                    'text': text_content,
                    'value': attrs.get('value', ''),
                    'type': attrs.get('type', 'DATE'),
                    'tid': attrs.get('tid', ''),
                    'context': context,
                    'event': event_text
                })
            
            return temporal_expressions
            
        finally:
            if os.path.exists(input_file):
                os.unlink(input_file)
    
    @staticmethod
    def extract_context(full_text, date_text, window=150):
        """Extract context around a date"""
        # Find all occurrences of the date in the text
        import re
        
        # Escape special regex characters in date_text
        escaped_date = re.escape(date_text)
        
        # Find all matches
        matches = list(re.finditer(escaped_date, full_text, re.IGNORECASE))
        
        if not matches:
            return date_text
        
        # Use the first match
        match = matches[0]
        start = max(0, match.start() - window)
        end = min(len(full_text), match.end() + window)
        
        context = full_text[start:end]
        
        # Clean up context
        if start > 0:
            # Find the start of the sentence
            sentence_start = context.find('. ')
            if sentence_start > 0 and sentence_start < 50:
                context = context[sentence_start + 2:]
        
        if end < len(full_text):
            # Find the end of the sentence
            sentence_end = context.rfind('.')
            if sentence_end > len(context) - 50:
                context = context[:sentence_end + 1]
        
        return context.strip()
    
    @staticmethod
    def extract_event_from_context(context, date_text):
        """Extract the main event from context"""
        # Split context into sentences
        sentences = re.split(r'[.!?]+', context)
        
        # Find the sentence containing the date
        for sentence in sentences:
            if date_text in sentence:
                # Clean and return the sentence
                event = sentence.strip()
                
                # Extract key action verbs and subjects
                # Common patterns: "X was founded", "Y released Z", "A announced B"
                patterns = [
                    r'(\w+)\s+(?:was|were)\s+(\w+)',
                    r'(\w+)\s+(?:released|launched|introduced|announced|unveiled)\s+(.+)',
                    r'(?:The|A|An)\s+(.+?)\s+(?:was|were)\s+(.+)',
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, event, re.IGNORECASE)
                    if match:
                        return event
                
                return event
        
        # If no sentence found, return first sentence
        if sentences:
            return sentences[0].strip()
        
        return context[:100] + "..."
    
    @staticmethod
    def enhance_with_ai(text, temporal_expressions):
        """Enhance timeline with AI analysis"""
        try:
            # Get OpenAI API key from environment
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                return temporal_expressions
            
            openai.api_key = api_key
            
            # Create prompt
            prompt = f"""
            Analyze this text and the temporal expressions found. 
            Add context and identify key events for each date.
            
            Text: {text[:2000]}...
            
            Temporal expressions found:
            {json.dumps(temporal_expressions[:10], indent=2)}
            
            For each temporal expression, provide:
            1. A clear event headline
            2. Brief context (1-2 sentences)
            3. Event significance (high/medium/low)
            
            Return as JSON array.
            """
            
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "You are a timeline analysis expert."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            ai_analysis = json.loads(response.choices[0].message.content)
            
            # Merge AI analysis with HeidelTime results
            for i, expr in enumerate(temporal_expressions[:len(ai_analysis)]):
                if i < len(ai_analysis):
                    expr['headline'] = ai_analysis[i].get('headline', expr['text'])
                    expr['context'] = ai_analysis[i].get('context', '')
                    expr['significance'] = ai_analysis[i].get('significance', 'medium')
            
            return temporal_expressions
            
        except Exception as e:
            print(f"AI enhancement error: {e}")
            return temporal_expressions
    
    @staticmethod
    def create_timeline_json(temporal_expressions, title="Timeline"):
        """Create TimelineJS format"""
        events = []
        
        for expr in temporal_expressions:
            # Parse date
            date_parts = {}
            if expr.get('value'):
                parts = expr['value'].split('-')
                if len(parts) >= 1 and parts[0].isdigit():
                    date_parts['year'] = int(parts[0])
                if len(parts) >= 2 and parts[1].isdigit():
                    date_parts['month'] = int(parts[1])
                if len(parts) >= 3 and parts[2].isdigit():
                    date_parts['day'] = int(parts[2])
            
            if date_parts:
                # Use the extracted event as headline, or the date text if no event
                headline = expr.get('event', '') or expr.get('headline', '') or expr['text']
                
                # Use context for the description
                text_content = expr.get('context', '')
                
                # If we have both event and context, make it cleaner
                if expr.get('event') and len(expr['event']) < len(text_content):
                    headline = expr['event']
                
                event = {
                    'start_date': date_parts,
                    'text': {
                        'headline': headline,
                        'text': text_content
                    }
                }
                events.append(event)
        
        return {
            'title': {
                'text': {
                    'headline': title,
                    'text': f"Extracted {len(temporal_expressions)} temporal expressions"
                }
            },
            'events': events
        }

# Initialize database
Database.init_db()

@app.route('/')
def index():
    """Main interface"""
    return render_template('index_minimal.html')

@app.route('/api/sources', methods=['GET'])
def get_sources():
    """Get all sources"""
    sources = Database.get_sources()
    return jsonify(sources)

@app.route('/api/sources', methods=['POST'])
def add_source():
    """Add a new source"""
    data = request.json
    source_type = data.get('type')
    
    if source_type == 'url':
        # Extract content from URL
        url_data = TimelineExtractor.extract_from_url(data['url'])
        if 'error' in url_data:
            return jsonify({'error': url_data['error']}), 400
        
        source_id = Database.add_source(
            title=url_data['title'],
            source_type='url',
            content=url_data['text'],
            url=data['url']
        )
        
    elif source_type == 'text':
        source_id = Database.add_source(
            title=data.get('title', 'Text Input'),
            source_type='text',
            content=data['content']
        )
        
    elif source_type == 'file':
        # Handle file upload
        file = request.files.get('file')
        if file:
            filename = hashlib.md5(file.filename.encode()).hexdigest() + Path(file.filename).suffix
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            source_id = Database.add_source(
                title=file.filename,
                source_type='file',
                content=content,
                file_path=filepath
            )
    
    return jsonify({'source_id': source_id})

@app.route('/api/extract/<int:source_id>', methods=['POST'])
def extract_timeline(source_id):
    """Extract timeline from a source"""
    try:
        use_ai = request.json.get('use_ai', False)
        
        # Get source
        conn = sqlite3.connect(app.config['DATABASE'])
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM sources WHERE id = ?', (source_id,))
        row = c.fetchone()
        source = dict(row) if row else None
        conn.close()
        
        if not source:
            return jsonify({'error': 'Source not found'}), 404
        
        if not source.get('content'):
            return jsonify({'error': 'Source has no content'}), 400
        
        # Extract with HeidelTime
        print(f"Extracting from source {source_id}: {source['title']}")
        temporal_expressions = TimelineExtractor.extract_with_heideltime(source['content'])
        print(f"Found {len(temporal_expressions)} temporal expressions")
        
        # Enhance with AI if requested
        if use_ai and temporal_expressions:
            print("Enhancing with AI...")
            temporal_expressions = TimelineExtractor.enhance_with_ai(
                source['content'], 
                temporal_expressions
            )
        
        # Create timeline
        timeline_data = TimelineExtractor.create_timeline_json(
            temporal_expressions,
            title=source['title']
        )
        
        # Save to database
        timeline_id = Database.save_timeline(
            source_id,
            timeline_data,
            len(temporal_expressions),
            ai_enhanced=use_ai
        )
        
        return jsonify({
            'timeline_id': timeline_id,
            'expressions_count': len(temporal_expressions),
            'timeline_data': timeline_data
        })
        
    except Exception as e:
        print(f"Error in extract_timeline: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/timeline/<int:timeline_id>')
def get_timeline(timeline_id):
    """Get timeline data"""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM timelines WHERE id = ?', (timeline_id,))
    timeline = dict(c.fetchone())
    conn.close()
    
    if timeline:
        timeline['timeline_data'] = json.loads(timeline['timeline_data'])
    
    return jsonify(timeline)

@app.route('/view/<int:timeline_id>')
def view_timeline(timeline_id):
    """View timeline page"""
    return render_template('timeline.html', timeline_id=timeline_id)

if __name__ == '__main__':
    app.run(debug=True, port=5001)