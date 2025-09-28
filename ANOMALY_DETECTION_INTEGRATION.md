# Anomaly Detection Integration

## Overview
This integration adds automatic anomaly detection to your video analysis system. When users upload a video, the system now automatically sends it to both:

1. **Google Cloud Video Intelligence API** (existing functionality)
2. **Anomaly Detection API** (new functionality at `http://localhost:8000/predict_video_with_npy`)

## Features Added

### 1. Automatic Anomaly Detection
- **Endpoint**: `http://localhost:8000/predict_video_with_npy`
- **Method**: POST
- **Content-Type**: multipart/form-data
- **Parameter**: `file` (video file)
- **Supported Formats**: .mp4, .avi, .mov, .mkv, .wmv, .flv, .webm

### 2. Smart Processing Flow
- Both GCP processing and anomaly detection run in parallel for efficiency
- Anomaly results are shown after GCP processing completes to avoid overwhelming the user
- If GCP processing is not active, anomaly results are shown immediately

### 3. User Notifications
- **Safe Video**: ✅ "Video Analysis: This video appears normal with no anomalies detected."
- **Anomaly Detected**: ⚠️ "Anomaly Detected: This video appears to contain unusual or potentially concerning content."
- **Service Unavailable**: ❌ "Anomaly Detection Failed: Unable to analyze video for anomalies."

### 4. Visual Indicators
- **Processing Banner**: Shows when anomaly detection is in progress
- **Chat Status**: Displays anomaly detection progress in the chat window
- **Notifications**: Toast notifications appear in the top-right corner

### 5. Chat Integration
- Anomaly detection results are automatically added to the chat conversation
- Results include appropriate icons and formatting for easy understanding
- Timestamps in chat messages are clickable to jump to specific video moments

## Technical Implementation

### Frontend Changes (index.html)
1. **Enhanced `handleVideoUploadForChat` function**:
   - Sends video to both GCP and anomaly detection APIs in parallel
   - Handles different response formats from the anomaly detection API
   - Manages loading states and error handling

2. **New Helper Functions**:
   - `waitForGCPCompletion()`: Ensures anomaly results show after GCP processing
   - `showNotification()`: Displays toast notifications to users
   - `jumpToTimestamp()`: Allows clicking on timestamps in chat messages

3. **UI Enhancements**:
   - Progress indicators for anomaly detection
   - Status banners showing processing state
   - Chat status indicators

### API Integration Details
The system expects the anomaly detection API to return JSON in one of these formats:

```json
// Format 1: Numeric prediction
{
  "prediction": 1  // 1 = anomaly, 0 = normal
}

// Format 2: String result
{
  "result": "anomaly detected"  // or "normal"
}
```

### Error Handling
- **Network Errors**: Gracefully handled with user-friendly messages
- **API Unavailable**: Shows notification and continues with GCP processing
- **Invalid Responses**: Handles unexpected response formats
- **Timeout**: Automatic retry logic for temporary failures

## Usage Instructions

### For Users
1. **Upload Video**: Drag and drop or click to select a video file
2. **Automatic Processing**: Both GCP and anomaly detection start automatically
3. **View Results**: 
   - Anomaly detection results appear in chat after GCP processing completes
   - Notifications show in the top-right corner
   - Processing status is visible in the upload area and chat

### For Developers
1. **Start Anomaly Detection Service**: Ensure your anomaly detection API is running on `http://localhost:8000`
2. **Test Integration**: Upload a test video and verify both APIs are called
3. **Monitor Logs**: Check browser console for detailed API response information

## Configuration

### Anomaly Detection API Requirements
- **URL**: `http://localhost:8000/predict_video_with_npy`
- **Method**: POST
- **Content-Type**: multipart/form-data
- **File Parameter**: `file`
- **Response**: JSON with prediction/result field

### Customization Options
You can modify the following in `index.html`:

1. **API Endpoint**: Change the URL in the `anomalyDetection` fetch call
2. **Response Handling**: Modify the response parsing logic in `handleVideoUploadForChat`
3. **UI Messages**: Update notification messages and chat responses
4. **Timing**: Adjust polling intervals and timeout values

## Troubleshooting

### Common Issues
1. **Anomaly API Not Responding**:
   - Check if the service is running on port 8000
   - Verify the endpoint URL is correct
   - Check network connectivity

2. **CORS Issues**:
   - Ensure the anomaly detection API allows cross-origin requests
   - Add appropriate CORS headers to the API response

3. **File Format Issues**:
   - Verify the anomaly detection API supports the uploaded video format
   - Check file size limits on both APIs

### Debug Information
- Open browser Developer Tools (F12)
- Check Console tab for detailed error messages
- Monitor Network tab to see API requests and responses
- Look for "Anomaly detection response:" logs for API response details

## Future Enhancements

### Potential Improvements
1. **Confidence Scores**: Display confidence levels for anomaly predictions
2. **Detailed Analysis**: Show specific types of anomalies detected
3. **Batch Processing**: Support for multiple video uploads
4. **Historical Data**: Store and display anomaly detection history
5. **Custom Thresholds**: Allow users to set sensitivity levels

### Integration Options
1. **Database Storage**: Save anomaly detection results for analytics
2. **Email Alerts**: Notify administrators of detected anomalies
3. **API Webhooks**: Send results to external systems
4. **Real-time Processing**: Stream processing for live video feeds

## Security Considerations

### Data Privacy
- Videos are processed locally and sent to specified APIs only
- No video data is stored permanently unless explicitly configured
- Anomaly detection results are shown only to the uploading user

### API Security
- Ensure anomaly detection API uses HTTPS in production
- Implement proper authentication if required
- Validate file types and sizes to prevent abuse
- Rate limiting to prevent API overload

## Support

For issues related to:
- **GCP Integration**: Check existing GCP setup documentation
- **Anomaly Detection**: Verify your anomaly detection service is properly configured
- **Frontend Issues**: Check browser console for JavaScript errors
- **API Integration**: Monitor network requests in browser developer tools