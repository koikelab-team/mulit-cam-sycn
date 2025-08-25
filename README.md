# GoPro Video Synchronization Script

This Python script synchronizes multiple GoPro Hero 13 Black videos based on their embedded timecodes and creates both individual synchronized videos and a combined preview video.

## Features

- **Automatic Timecode Detection**: Reads timecode metadata from GoPro videos
- **Precise Synchronization**: Uses HYBRID method (setpts + trim) for perfect sync
- **Equal Length Output**: All videos are trimmed to the same duration
- **Multiple Output Formats**: Creates both individual videos and a 2x2 grid preview
- **High Quality**: Outputs 1920x1080 resolution for individual files

## Requirements

- **Python 3.6+**
- **FFmpeg** (must be installed and accessible in PATH)
- **FFprobe** (included with FFmpeg)

## Installation

### 1. Install FFmpeg

**Windows:**
- Download from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html)
- Extract to a folder and add the `bin` folder to your system PATH

**macOS:**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install ffmpeg
```

### 2. Verify Installation

Open a terminal/command prompt and run:
```bash
ffmpeg -version
ffprobe -version
```

Both commands should display version information.

## Usage

### 1. Prepare Your Videos

Create the following folder structure:
```
your_project/
├── videos/                    # Place your GoPro videos here
│   ├── 0066_GX010001.MP4
│   ├── 2994_GX010001.MP4
│   ├── 7139_GX010001.MP4
│   └── 9752_GX010001.MP4
├── synced/                    # Output folder (will be created automatically)
└── gopro_sync.py             # This script
```

### 2. Run the Script

```bash
python gopro_sync.py
```

### 3. Wait for Processing

The script will:
1. Analyze all video files and extract timecode information
2. Calculate synchronization delays
3. Create individual synchronized videos in the `synced/` folder
4. Create a 2x2 grid preview video

## Output Files

After successful execution, you'll find these files in the `synced/` folder:

- **`sync_0066_GX010001.MP4`** - First synchronized video (1920x1080)
- **`sync_2994_GX010001.MP4`** - Second synchronized video (1920x1080)
- **`sync_7139_GX010001.MP4`** - Third synchronized video (1920x1080)
- **`sync_9752_GX010001.MP4`** - Fourth synchronized video (1920x1080)
- **`gopro_sync_preview.mp4`** - 2x2 grid preview (3840x2160)

## How It Works

### 1. Timecode Analysis
- Reads embedded timecode from each video's metadata
- Parses timecode format: `HH:MM:SS;FF` (hours:minutes:seconds;frames)
- Calculates frame-level synchronization delays

### 2. HYBRID Synchronization Method
- **Step 1**: Uses `setpts` filter to adjust presentation timestamps
- **Step 2**: Applies `trim` filter to ensure equal video lengths
- **Result**: Perfect synchronization with consistent duration

### 3. Video Processing
- Scales individual videos to 1920x1080
- Creates preview video in 2x2 grid layout (960x540 per quadrant)
- Uses H.264 encoding with optimal quality settings

## Technical Details

- **Input Format**: GoPro MP4 files with embedded timecode metadata
- **Output Codec**: H.264 with yuv420p pixel format
- **Quality**: CRF 23 (high quality, good compression)
- **Preset**: Fast encoding for reasonable processing time
- **Frame Rate**: Preserves original frame rate (typically 29.97 fps)

## Troubleshooting

### Common Issues

**"ffmpeg not found" error:**
- Ensure FFmpeg is installed and added to your system PATH
- Restart your terminal/command prompt after installation

**"Video file not found" error:**
- Check that your videos are in the `videos/` folder
- Verify file names match exactly (case-sensitive)

**Synchronization issues:**
- Ensure all videos have valid timecode metadata
- Check that videos were recorded with synchronized timecodes
- Verify all videos have the same frame rate

### Performance Tips

- **Processing Time**: Depends on video length and computer performance
- **Storage**: Ensure sufficient disk space for output files
- **Memory**: Close other applications during processing for best performance

## Use Cases

- **Multi-camera shoots**: Synchronize footage from multiple GoPro cameras
- **Action sports**: Combine different camera angles with perfect timing
- **Documentary**: Align multiple camera perspectives
- **Video editing**: Create synchronized source files for post-production

## File Naming Convention

The script automatically names output files with the `sync_` prefix:
- Input: `0066_GX010001.MP4` → Output: `sync_0066_GX010001.MP4`
- Input: `2994_GX010001.MP4` → Output: `sync_2994_GX010001.MP4`

## Support

If you encounter issues:
1. Check that FFmpeg is properly installed
2. Verify your video files have valid timecode metadata
3. Ensure the folder structure matches the requirements
4. Check the console output for specific error messages

## License

This script is provided as-is for educational and personal use. Feel free to modify and adapt for your specific needs.
