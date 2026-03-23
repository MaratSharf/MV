# Project Overview

**tvsrus_openCV** is a Python-based computer vision project that uses OpenCV for real-time line detection and tracking. The application monitors a video feed (from a camera or video file) to detect vertical lines and tracks their presence for a required duration of 10 seconds.

## Purpose

The project is designed to:
- Detect dark vertical lines on a light background using thresholding and contour analysis
- Track the line continuously for a specified duration (10 seconds by default)
- Provide visual feedback with success/error messages and a countdown timer
- Handle line interruption scenarios (e.g., if the line disappears before the timer completes)

## Technologies

- **Python 3** - Main programming language
- **OpenCV (cv2)** - Computer vision library for image processing
- **NumPy** - Numerical operations for array handling

## Project Structure

```
tvsrus_openCV/
├── line_tracker.py    # Main script for line detection and tracking
└── video/
    └── 0316.mp4       # Sample video file for testing
```

## Configuration Parameters

The script uses the following tunable parameters (defined at the top of `line_tracker.py`):

| Parameter | Default | Description |
|-----------|---------|-------------|
| `THRESHOLD_VALUE` | 70 | Threshold for binary inversion (adjust based on lighting) |
| `MIN_LINE_AREA` | 500 | Minimum contour area to be considered a line |
| `MAX_LINE_WIDTH` | 1150 | Maximum width of bounding rectangle (line should be narrow) |
| `MIN_LINE_HEIGHT` | 100 | Minimum height of bounding rectangle (line should be long) |
| `required_duration` | 10 | Required tracking duration in seconds |

## Running the Project

### Prerequisites

Install the required dependencies:

```bash
pip install opencv-python numpy
```

### Execution

Run the line tracker script:

```bash
python line_tracker.py
```

The script will:
1. Open the default camera (index 0)
2. Process frames in real-time
3. Display a window titled "Line Tracking" with detection results
4. Show a countdown timer when a line is detected
5. Exit automatically after 10 seconds of continuous line detection, or if the line is lost

### Controls

- Press **`q`** to quit the application at any time

## Algorithm

1. **Frame Capture**: Acquires frames from the webcam
2. **Preprocessing**: Converts to grayscale and applies Gaussian blur
3. **Thresholding**: Uses `THRESH_BINARY_INV` to segment dark lines on light backgrounds
4. **Contour Detection**: Finds external contours in the binary image
5. **Line Filtering**: Filters contours by area and aspect ratio (narrow width, tall height)
6. **Tracking Logic**: 
   - Starts a timer when a line is first detected
   - Resets with an error if the line is lost before 10 seconds
   - Displays "SUCCESS!" when the line is tracked for the full duration

## Notes

- The threshold value and size parameters need experimental tuning based on:
  - Lighting conditions
  - Camera distance from the target
  - Actual line dimensions
- To use a video file instead of a camera, modify the `VideoCapture` initialization:
  ```python
  cap = cv2.VideoCapture("video/0316.mp4")
  ```
- For light lines on a dark background, change `THRESH_BINARY_INV` to `THRESH_BINARY`
