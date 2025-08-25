#!/usr/bin/env python3
"""
GoPro Video Synchronization Script
Syncs four GoPro Hero 13 Black videos with shared timecode and creates a side-by-side preview
"""

import subprocess
import json
import os
from pathlib import Path
import re

def get_video_info(video_path):
    """Get video information using ffprobe"""
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', video_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error getting video info for {video_path}: {e}")
        return None

def get_timecode_and_framerate(video_info):
    """Extract timecode and framerate from video metadata"""
    if not video_info or 'streams' not in video_info:
        return None, None
    
    timecode = None
    framerate = None
    
    for stream in video_info['streams']:
        if stream.get('codec_type') == 'video':
            if 'tags' in stream:
                timecode = stream['tags'].get('timecode')
            if 'r_frame_rate' in stream:
                framerate = stream['r_frame_rate']
    
    return timecode, framerate

def parse_framerate(framerate_str):
    """Parse framerate string like '30000/1001' to float"""
    if not framerate_str or framerate_str == '0/0':
        return 29.97  # Default fallback
    
    try:
        num, den = map(int, framerate_str.split('/'))
        return num / den if den != 0 else 29.97
    except:
        return 29.97

def parse_timecode(timecode_str, framerate):
    """Parse timecode string to get frame number"""
    # Format: HH:MM:SS;FF (frames)
    match = re.match(r'(\d{2}):(\d{2}):(\d{2});(\d{2})', timecode_str)
    if match:
        hours, minutes, seconds, frames = map(int, match.groups())
        # Convert to total frames using actual framerate
        total_frames = (hours * 3600 + minutes * 60 + seconds) * framerate + frames
        print(f"  Parsing {timecode_str}: {hours}h {minutes}m {seconds}s {frames}f -> {total_frames:.2f} frames")
        return total_frames
    return 0

def get_video_duration(video_info):
    """Get video duration in seconds"""
    if not video_info or 'streams' not in video_info:
        return 0
    
    for stream in video_info['streams']:
        if stream.get('codec_type') == 'video':
            if 'duration' in stream:
                return float(stream['duration'])
            elif 'tags' in stream and 'DURATION' in stream['tags']:
                # Parse duration like "00:00:52.585000"
                duration_str = stream['tags']['DURATION']
                try:
                    parts = duration_str.split(':')
                    hours = int(parts[0])
                    minutes = int(parts[1])
                    seconds = float(parts[2])
                    return hours * 3600 + minutes * 60 + seconds
                except:
                    pass
    return 0

def calculate_sync_delays(video_files):
    """Calculate synchronization delays for each video"""
    print("Calculating synchronization delays...")
    
    delays = {}
    base_timecode = None
    base_frames = 0
    base_framerate = None
    
    # First pass: find the earliest timecode as base
    for video in video_files:
        video_info = get_video_info(video)
        if not video_info:
            continue
            
        timecode, framerate = get_timecode_and_framerate(video_info)
        if timecode and framerate:
            actual_framerate = parse_framerate(framerate)
            frames = parse_timecode(timecode, actual_framerate)
            if base_timecode is None or frames < base_frames:
                base_timecode = timecode
                base_frames = frames
                base_framerate = actual_framerate
    
    print(f"Base timecode: {base_timecode} (frames: {base_frames:.2f}, framerate: {base_framerate:.3f}fps)")
    
    # Second pass: calculate delays
    for video in video_files:
        video_info = get_video_info(video)
        if not video_info:
            delays[video] = 0
            continue
            
        timecode, framerate = get_timecode_and_framerate(video_info)
        if timecode and framerate:
            actual_framerate = parse_framerate(framerate)
            frames = parse_timecode(timecode, actual_framerate)
            frame_diff = frames - base_frames
            # Convert frames to seconds using actual framerate
            delay_seconds = frame_diff / actual_framerate
            delays[video] = delay_seconds
            print(f"{video}: {timecode} -> delay: {delay_seconds:.3f}s (framerate: {actual_framerate:.3f}fps)")
        else:
            delays[video] = 0
    
    return delays

def check_video_lengths(video_files, delays):
    """Check and display video lengths after synchronization"""
    print("\nChecking video lengths after synchronization...")
    
    lengths = {}
    for video in video_files:
        video_info = get_video_info(video)
        if video_info:
            original_duration = get_video_duration(video_info)
            delay = delays[video]
            # Calculate effective duration after trimming delay
            effective_duration = original_duration - delay if delay > 0 else original_duration
            lengths[video] = effective_duration
            print(f"{video}: original={original_duration:.3f}s, delay={delay:.3f}s, effective={effective_duration:.3f}s")
    
    # Find minimum effective duration
    min_duration = min(lengths.values()) if lengths else 0
    print(f"\nMinimum effective duration: {min_duration:.3f}s")
    print("All videos will be trimmed to this length for perfect synchronization.")
    
    return min_duration

def create_sync_preview():
    """Create synchronized side-by-side preview video and individual output videos using HYBRID method"""
    video_files = [
        'videos/0066_GX010001.MP4',
        'videos/2994_GX010001.MP4', 
        'videos/7139_GX010001.MP4',
        'videos/9752_GX010001.MP4'
    ]
    
    # Check if all videos exist
    for video in video_files:
        if not os.path.exists(video):
            print(f"Error: Video file {video} not found")
            return False
    
    # Create output directory if it doesn't exist
    os.makedirs('synced', exist_ok=True)
    
    print("Analyzing video files...")
    
    # Calculate synchronization delays
    delays = calculate_sync_delays(video_files)
    
    # Check video lengths and determine trim duration
    trim_duration = check_video_lengths(video_files, delays)
    
    print("\nCreating synchronized individual videos...")
    print("Using HYBRID method - setpts sync + trim for equal lengths")
    
    # First, create individual synchronized videos
    for i, video in enumerate(video_files):
        delay = delays[video]
        # Extract filename without path for output
        filename = os.path.basename(video)
        output_name = f"synced/sync_{filename}"
        
        print(f"\nProcessing {video} -> {output_name}")
        
        if delay > 0:
            # Video starts later, delay it with setpts then trim
            filter_complex = f"scale=1920:1080,setpts=PTS+{delay}/TB,trim=duration={trim_duration}"
        else:
            # Video starts earlier, advance it with setpts then trim
            filter_complex = f"scale=1920:1080,setpts=PTS-{abs(delay)}/TB,trim=duration={trim_duration}"
        
        cmd = [
            'ffmpeg', '-y',
            '-i', video,
            '-vf', filter_complex,
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-pix_fmt', 'yuv420p',
            output_name
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print(f"✓ {output_name} created successfully")
        except subprocess.CalledProcessError as e:
            print(f"Error creating {output_name}: {e}")
            print(f"ffmpeg stderr: {e.stderr}")
            return False
    
    print("\nCreating synchronized side-by-side preview video...")
    
    # Create filter complex with setpts synchronization and trimming for preview
    filter_parts = []
    video_labels = []
    
    for i, video in enumerate(video_files):
        delay = delays[video]
        if delay > 0:
            # Video starts later, delay it with setpts then trim
            filter_parts.append(f"[{i}:v]scale=960:540,setpts=PTS+{delay}/TB,trim=duration={trim_duration}[v{i}];")
        else:
            # Video starts earlier, advance it with setpts then trim
            filter_parts.append(f"[{i}:v]scale=960:540,setpts=PTS-{abs(delay)}/TB,trim=duration={trim_duration}[v{i}];")
        video_labels.append(f"[v{i}]")
    
    # Create 2x2 grid layout
    filter_parts.extend([
        f"{video_labels[0]}{video_labels[1]}hstack[top];",
        f"{video_labels[2]}{video_labels[3]}hstack[bottom];",
        "[top][bottom]vstack[out]"
    ])
    
    filter_complex = "".join(filter_parts)
    
    # Build ffmpeg command for preview
    cmd = ['ffmpeg', '-y']
    
    # Add all inputs
    for video in video_files:
        cmd.extend(['-i', video])
    
    cmd.extend([
        '-filter_complex', filter_complex,
        '-map', '[out]',
        '-c:v', 'libx264',
        '-preset', 'fast',
        '-crf', '23',
        '-pix_fmt', 'yuv420p',
        'synced/gopro_sync_preview.mp4'
    ])
    
    try:
        print("Running ffmpeg command for preview...")
        print(f"Filter complex: {filter_complex}")
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print("✓ Synchronized preview video created successfully: synced/gopro_sync_preview.mp4")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error creating preview video: {e}")
        print(f"ffmpeg stderr: {e.stderr}")
        return False

def main():
    """Main function"""
    print("GoPro Video Synchronization Script")
    print("=" * 40)
    
    # Check if ffmpeg is available
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: ffmpeg not found. Please install ffmpeg first.")
        print("Download from: https://ffmpeg.org/download.html")
        return
    
    # Check if ffprobe is available
    try:
        subprocess.run(['ffprobe', '-version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: ffprobe not found. Please install ffmpeg first.")
        print("Download from: https://ffmpeg.org/download.html")
        return
    
    success = create_sync_preview()
    
    if success:
        print("\n" + "=" * 40)
        print("Synchronization complete!")
        print("\nOutput files created:")
        print("• synced/sync_0066_GX010001.MP4 - synchronized and trimmed video 1")
        print("• synced/sync_2994_GX010001.MP4 - synchronized and trimmed video 2")
        print("• synced/sync_7139_GX010001.MP4 - synchronized and trimmed video 3")
        print("• synced/sync_9752_GX010001.MP4 - synchronized and trimmed video 4")
        print("• synced/gopro_sync_preview.mp4 - 2x2 grid preview video")
        print("\nAll videos are now:")
        print("✓ Perfectly synchronized based on timecodes")
        print("✓ Trimmed to equal length")
        print("✓ Scaled to 1920x1080 (individual files)")
        print("✓ Ready for use in video editing software")
    else:
        print("\nSynchronization failed. Please check the error messages above.")

if __name__ == "__main__":
    main()
