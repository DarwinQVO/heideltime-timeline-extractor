#!/usr/bin/env python3
"""
HeidelTime Integration for Timeline Extraction
Final working implementation
"""

import os
import subprocess
import tempfile
import re
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

class HeidelTimeTimelineExtractor:
    """Complete HeidelTime timeline extractor"""
    
    def __init__(self):
        self.heideltime_dir = Path("/Users/darwinborges/deep-research-chat/heideltime-maven/heideltime")
        self.jar_path = self.heideltime_dir / "target" / "de.unihd.dbs.heideltime.standalone.jar"
        self.config_path = self.heideltime_dir / "conf" / "config.props"
        self.dependency_path = self.heideltime_dir / "target" / "dependency"
        
    def extract_temporal_with_heideltime(self, text: str, dct: Optional[str] = None) -> Dict[str, Any]:
        """Extract temporal expressions using HeidelTime JAR"""
        if dct is None:
            dct = datetime.now().strftime('%Y-%m-%d')
        
        # Create temporary input file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tmp:
            tmp.write(text)
            input_file = tmp.name
        
        try:
            # Build classpath
            classpath = f"{self.jar_path}:{self.dependency_path}/*"
            
            # Run HeidelTime
            cmd = [
                'java', '-cp', classpath,
                'de.unihd.dbs.heideltime.standalone.HeidelTimeStandalone',
                input_file,
                '-l', 'english',
                '-t', 'news',
                '-dct', dct,
                '-c', str(self.config_path),  # Add config path
                '-pos', 'no'  # Skip POS tagging to avoid TreeTagger dependency
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(self.heideltime_dir))
            output = result.stdout + result.stderr
            
            # Parse output
            temporal_expressions = self._parse_heideltime_output(output)
            
            # Create timeline events
            events = self._create_timeline_events(temporal_expressions, text)
            
            return {
                'temporal_expressions': temporal_expressions,
                'events': events,
                'total': len(temporal_expressions),
                'raw_output': output
            }
            
        finally:
            # Clean up
            if os.path.exists(input_file):
                os.unlink(input_file)
    
    def _parse_heideltime_output(self, output: str) -> List[Dict]:
        """Parse HeidelTime output to extract TIMEX3 tags"""
        temporal_expressions = []
        
        # Find all TIMEX3 tags
        pattern = r'<TIMEX3([^>]*)>([^<]*)</TIMEX3>'
        
        for match in re.finditer(pattern, output):
            attrs_str = match.group(1)
            text_content = match.group(2)
            
            # Extract attributes
            attrs = {}
            for attr_match in re.finditer(r'(\w+)="([^"]*)"', attrs_str):
                attrs[attr_match.group(1)] = attr_match.group(2)
            
            temporal_expressions.append({
                'text': text_content,
                'value': attrs.get('value', ''),
                'type': attrs.get('type', 'DATE'),
                'tid': attrs.get('tid', '')
            })
        
        return temporal_expressions
    
    def _create_timeline_events(self, temporal_expressions: List[Dict], text: str) -> List[Dict]:
        """Create timeline events from temporal expressions"""
        # Split text into sentences
        sentences = [s.strip() for s in re.split(r'[.!?]+', text) if s.strip()]
        
        events = []
        for expr in temporal_expressions:
            # Find the sentence containing this expression
            for sentence in sentences:
                if expr['text'] in sentence:
                    # Parse the normalized date
                    normalized = expr['value']
                    
                    # Create event
                    event = {
                        'start_date': self._format_date_for_timeline(normalized),
                        'text': {
                            'headline': expr['text'],
                            'text': sentence
                        },
                        'type': expr['type'],
                        'normalized': normalized
                    }
                    
                    events.append(event)
                    break
        
        return events
    
    def _format_date_for_timeline(self, normalized: str) -> Dict[str, int]:
        """Format normalized date for TimelineJS"""
        # Handle different date formats
        if not normalized or normalized == 'PRESENT_REF':
            return {'year': datetime.now().year}
        
        # Handle XXXX patterns (recurring dates)
        if 'XXXX' in normalized:
            # Use current year for recurring dates
            normalized = normalized.replace('XXXX', str(datetime.now().year))
        
        # Parse different formats
        parts = normalized.split('-')
        date_dict = {}
        
        if len(parts) >= 1 and parts[0].isdigit():
            date_dict['year'] = int(parts[0])
        if len(parts) >= 2 and parts[1].isdigit():
            date_dict['month'] = int(parts[1])
        if len(parts) >= 3 and parts[2].isdigit():
            date_dict['day'] = int(parts[2])
        
        return date_dict if date_dict else {'year': datetime.now().year}
    
    def generate_timeline_json(self, text: str, title: str = "Timeline") -> Dict[str, Any]:
        """Generate complete TimelineJS JSON from text"""
        
        # Extract temporal information
        result = self.extract_temporal_with_heideltime(text)
        
        # Create TimelineJS format
        timeline_data = {
            'title': {
                'text': {
                    'headline': title,
                    'text': f"Extracted {result['total']} temporal expressions"
                }
            },
            'events': result['events']
        }
        
        return timeline_data
    
    def save_timeline_html(self, timeline_data: Dict, output_file: str = "timeline.html"):
        """Save timeline as interactive HTML"""
        
        html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>HeidelTime Timeline</title>
    <link title="timeline-styles" rel="stylesheet" 
          href="https://cdn.knightlab.com/libs/timeline3/latest/css/timeline.css">
    <script src="https://cdn.knightlab.com/libs/timeline3/latest/js/timeline.js"></script>
    <style>
        html, body {
            height: 100%;
            margin: 0;
            padding: 0;
        }
        #timeline-embed {
            height: 100%;
        }
    </style>
</head>
<body>
    <div id='timeline-embed' style="width: 100%; height: 600px"></div>
    <script type="text/javascript">
        var timeline_json = """ + json.dumps(timeline_data, indent=2) + """;
        
        window.timeline = new TL.Timeline('timeline-embed', timeline_json);
    </script>
</body>
</html>"""
        
        with open(output_file, 'w') as f:
            f.write(html_template)
        
        print(f"✅ Timeline saved to {output_file}")
        return output_file

def test_heideltime_timeline():
    """Test HeidelTime timeline extraction"""
    
    print("=" * 60)
    print("🚀 HeidelTime Timeline Extraction Test")
    print("=" * 60)
    
    test_text = """
    On January 15, 2024, Apple announced its new Vision Pro headset, marking a significant 
    milestone in augmented reality technology. The company had been working on this project 
    since 2018, investing billions in research and development.
    
    In March 2023, Meta released Quest 3, their latest VR headset. The competition in the 
    AR/VR space intensified throughout 2023, with multiple companies vying for market dominance.
    
    The annual technology conference will be held on December 5th, 2024, where industry 
    leaders will discuss the future of immersive technologies. Last year's conference in 
    November 2023 attracted over 5,000 attendees.
    
    Looking back, the journey began in 2016 when the first consumer VR headsets were released.
    By 2020, the pandemic accelerated adoption of virtual technologies. In June 2021, 
    Apple acquired NextVR to strengthen their position in the space.
    """
    
    extractor = HeidelTimeTimelineExtractor()
    
    # Extract temporal expressions
    print("\n📝 Extracting temporal expressions...")
    result = extractor.extract_temporal_with_heideltime(test_text)
    
    # Debug: show raw output
    if 'raw_output' in result:
        print("\n🔍 Raw HeidelTime output:")
        print(result['raw_output'][:1000])  # First 1000 chars
    
    print(f"\n✅ Found {result['total']} temporal expressions:")
    for i, expr in enumerate(result['temporal_expressions'], 1):
        print(f"  {i}. '{expr['text']}' → {expr['value']} (type: {expr['type']})")
    
    # Generate timeline
    print("\n📊 Generating timeline...")
    timeline_data = extractor.generate_timeline_json(test_text, "Tech Industry Timeline")
    
    # Save as HTML
    output_file = extractor.save_timeline_html(timeline_data, "heideltime_timeline.html")
    
    # Save JSON data
    with open('heideltime_timeline.json', 'w') as f:
        json.dump(timeline_data, f, indent=2)
    
    print("\n💾 Results saved:")
    print(f"  - HTML: {output_file}")
    print(f"  - JSON: heideltime_timeline.json")
    
    return result

if __name__ == "__main__":
    test_heideltime_timeline()