#!/usr/bin/env python3
"""
HeidelTime Timeline Extraction System
Complete solution for extracting timelines from any text source
"""

import os
import sys
import subprocess
import tempfile
import re
import json
import argparse
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

class HeidelTimeSystem:
    """Complete HeidelTime system for timeline extraction"""
    
    def __init__(self):
        self.heideltime_dir = Path("/Users/darwinborges/deep-research-chat/heideltime-maven/heideltime")
        self.jar_path = self.heideltime_dir / "target" / "de.unihd.dbs.heideltime.standalone.jar"
        self.config_path = self.heideltime_dir / "conf" / "config.props"
        self.dependency_path = self.heideltime_dir / "target" / "dependency"
    
    def process_text(self, text: str, dct: Optional[str] = None, 
                    doc_type: str = 'news', language: str = 'english') -> Dict[str, Any]:
        """Process text with HeidelTime"""
        if dct is None:
            dct = datetime.now().strftime('%Y-%m-%d')
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp:
            tmp.write(text)
            input_file = tmp.name
        
        try:
            classpath = f"{self.jar_path}:{self.dependency_path}/*"
            
            cmd = [
                'java', '-cp', classpath,
                'de.unihd.dbs.heideltime.standalone.HeidelTimeStandalone',
                input_file,
                '-l', language,
                '-t', doc_type,
                '-dct', dct,
                '-c', str(self.config_path),
                '-pos', 'no'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(self.heideltime_dir))
            output = result.stdout + result.stderr
            
            return self._parse_output(output, text)
            
        finally:
            if os.path.exists(input_file):
                os.unlink(input_file)
    
    def _parse_output(self, output: str, original_text: str) -> Dict[str, Any]:
        """Parse HeidelTime output"""
        temporal_expressions = []
        
        # Extract TIMEX3 tags
        pattern = r'<TIMEX3([^>]*)>([^<]*)</TIMEX3>'
        
        for match in re.finditer(pattern, output):
            attrs_str = match.group(1)
            text_content = match.group(2)
            
            attrs = {}
            for attr_match in re.finditer(r'(\w+)="([^"]*)"', attrs_str):
                attrs[attr_match.group(1)] = attr_match.group(2)
            
            temporal_expressions.append({
                'text': text_content,
                'value': attrs.get('value', ''),
                'type': attrs.get('type', 'DATE'),
                'tid': attrs.get('tid', ''),
                'context': self._get_context(text_content, original_text)
            })
        
        # Create timeline events
        events = self._create_timeline_events(temporal_expressions)
        
        # Group by time periods
        timeline = self._organize_timeline(events)
        
        return {
            'temporal_expressions': temporal_expressions,
            'events': events,
            'timeline': timeline,
            'statistics': {
                'total_expressions': len(temporal_expressions),
                'date_types': self._count_types(temporal_expressions),
                'time_range': self._get_time_range(temporal_expressions)
            }
        }
    
    def _get_context(self, expression: str, text: str, context_size: int = 100) -> str:
        """Get context around temporal expression"""
        pos = text.find(expression)
        if pos == -1:
            return ""
        
        start = max(0, pos - context_size)
        end = min(len(text), pos + len(expression) + context_size)
        
        context = text[start:end]
        if start > 0:
            context = "..." + context
        if end < len(text):
            context = context + "..."
        
        return context
    
    def _create_timeline_events(self, expressions: List[Dict]) -> List[Dict]:
        """Create timeline events from temporal expressions"""
        events = []
        
        for expr in expressions:
            date_info = self._parse_date(expr['value'])
            if date_info:
                events.append({
                    'date': date_info,
                    'text': expr['text'],
                    'type': expr['type'],
                    'normalized': expr['value'],
                    'context': expr['context']
                })
        
        # Sort by date
        events.sort(key=lambda x: (
            x['date'].get('year', 0),
            x['date'].get('month', 0),
            x['date'].get('day', 0)
        ))
        
        return events
    
    def _parse_date(self, normalized: str) -> Optional[Dict[str, int]]:
        """Parse normalized date string"""
        if not normalized or normalized == 'PRESENT_REF':
            return None
        
        # Handle XXXX patterns
        if 'XXXX' in normalized:
            normalized = normalized.replace('XXXX', str(datetime.now().year))
        
        # Parse date components
        parts = normalized.split('-')
        date_dict = {}
        
        try:
            if len(parts) >= 1 and parts[0].isdigit():
                date_dict['year'] = int(parts[0])
            if len(parts) >= 2 and parts[1].isdigit():
                date_dict['month'] = int(parts[1])
            if len(parts) >= 3 and parts[2].isdigit():
                date_dict['day'] = int(parts[2])
        except ValueError:
            return None
        
        return date_dict if date_dict else None
    
    def _organize_timeline(self, events: List[Dict]) -> Dict[str, List[Dict]]:
        """Organize events by time periods"""
        timeline = {}
        
        for event in events:
            year = event['date'].get('year')
            if year:
                if year not in timeline:
                    timeline[year] = []
                timeline[year].append(event)
        
        return timeline
    
    def _count_types(self, expressions: List[Dict]) -> Dict[str, int]:
        """Count expression types"""
        types = {}
        for expr in expressions:
            t = expr['type']
            types[t] = types.get(t, 0) + 1
        return types
    
    def _get_time_range(self, expressions: List[Dict]) -> Optional[Dict[str, str]]:
        """Get time range from expressions"""
        years = []
        
        for expr in expressions:
            normalized = expr['value']
            if normalized and '-' in normalized:
                try:
                    year = int(normalized.split('-')[0])
                    if 1000 <= year <= 3000:  # Reasonable year range
                        years.append(year)
                except (ValueError, IndexError):
                    continue
        
        if years:
            return {
                'earliest': str(min(years)),
                'latest': str(max(years)),
                'span_years': max(years) - min(years)
            }
        return None
    
    def generate_timeline_html(self, result: Dict, title: str = "Timeline") -> str:
        """Generate TimelineJS HTML"""
        
        # Create TimelineJS format
        timeline_data = {
            'title': {
                'text': {
                    'headline': title,
                    'text': f"Found {result['statistics']['total_expressions']} temporal expressions"
                }
            },
            'events': []
        }
        
        # Add events
        for event in result['events']:
            if event['date']:
                tl_event = {
                    'start_date': event['date'],
                    'text': {
                        'headline': event['text'],
                        'text': event['context']
                    }
                }
                timeline_data['events'].append(tl_event)
        
        # Generate HTML
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <link title="timeline-styles" rel="stylesheet" 
          href="https://cdn.knightlab.com/libs/timeline3/latest/css/timeline.css">
    <script src="https://cdn.knightlab.com/libs/timeline3/latest/js/timeline.js"></script>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; }}
        .stats {{ background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        #timeline-embed {{ height: 600px; border: 1px solid #ddd; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
    <div class="stats">
        <h3>Statistics</h3>
        <p>Total temporal expressions: {result['statistics']['total_expressions']}</p>
        <p>Types: {json.dumps(result['statistics']['date_types'])}</p>
        {f"<p>Time range: {result['statistics']['time_range']['earliest']} - {result['statistics']['time_range']['latest']} ({result['statistics']['time_range']['span_years']} years)</p>" if result['statistics'].get('time_range') else ""}
    </div>
    <div id='timeline-embed'></div>
    <script type="text/javascript">
        var timeline_json = {json.dumps(timeline_data, indent=2)};
        window.timeline = new TL.Timeline('timeline-embed', timeline_json);
    </script>
</body>
</html>"""
        
        return html
    
    def process_file(self, file_path: str, output_dir: str = ".") -> Dict[str, str]:
        """Process a file and generate outputs"""
        
        # Read file
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Process with HeidelTime
        result = self.process_text(text)
        
        # Generate outputs
        base_name = Path(file_path).stem
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        # Save JSON
        json_file = output_dir / f"{base_name}_timeline.json"
        with open(json_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        # Save HTML
        html_file = output_dir / f"{base_name}_timeline.html"
        html_content = self.generate_timeline_html(result, title=f"Timeline: {base_name}")
        with open(html_file, 'w') as f:
            f.write(html_content)
        
        # Save summary
        summary_file = output_dir / f"{base_name}_summary.txt"
        with open(summary_file, 'w') as f:
            f.write(f"Timeline Extraction Summary\n")
            f.write(f"========================\n\n")
            f.write(f"Source: {file_path}\n")
            f.write(f"Processed: {datetime.now()}\n\n")
            f.write(f"Statistics:\n")
            f.write(f"- Total expressions: {result['statistics']['total_expressions']}\n")
            f.write(f"- Types: {json.dumps(result['statistics']['date_types'])}\n")
            if result['statistics'].get('time_range'):
                tr = result['statistics']['time_range']
                f.write(f"- Time range: {tr['earliest']} - {tr['latest']} ({tr['span_years']} years)\n")
            f.write(f"\nTemporal Expressions:\n")
            f.write("-" * 50 + "\n")
            for expr in result['temporal_expressions']:
                f.write(f"- '{expr['text']}' → {expr['value']} (type: {expr['type']})\n")
        
        return {
            'json': str(json_file),
            'html': str(html_file),
            'summary': str(summary_file)
        }

def main():
    parser = argparse.ArgumentParser(description='Extract timeline from text using HeidelTime')
    parser.add_argument('input', help='Input text file or string')
    parser.add_argument('-o', '--output', default='.', help='Output directory')
    parser.add_argument('-t', '--type', default='news', 
                       choices=['news', 'narrative', 'colloquial', 'scientific'],
                       help='Document type')
    parser.add_argument('-l', '--language', default='english', help='Language')
    parser.add_argument('-d', '--dct', help='Document creation time (YYYY-MM-DD)')
    parser.add_argument('--text', action='store_true', help='Treat input as text string')
    
    args = parser.parse_args()
    
    system = HeidelTimeSystem()
    
    if args.text:
        # Process text directly
        result = system.process_text(args.input, dct=args.dct, 
                                    doc_type=args.type, language=args.language)
        print(json.dumps(result, indent=2))
    else:
        # Process file
        if not os.path.exists(args.input):
            print(f"Error: File {args.input} not found")
            sys.exit(1)
        
        outputs = system.process_file(args.input, args.output)
        print(f"✅ Timeline extraction complete!")
        print(f"  JSON: {outputs['json']}")
        print(f"  HTML: {outputs['html']}")
        print(f"  Summary: {outputs['summary']}")

if __name__ == "__main__":
    main()