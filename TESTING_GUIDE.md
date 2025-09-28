# Testing Guide for Anomaly Detection Integration

## Quick Start Testing

### 1. Start the Mock Anomaly Detection Service
```bash
# Option 1: Use the batch file (Windows)
start_anomaly_mock.bat

# Option 2: Run directly with Python
python test_anomaly_integration.py
```

The mock service will start on `http://localhost:8000` and simulate the real anomaly detection API.

### 2. Start Your Main Application
```bash
# In a separate terminal/command prompt
python server.py
```

Your main application will start on `http://localhost:5000`.

### 3. Test the Integration
1. Open your browser and go to `http://localhost:5000`
2. Upload a video file (drag & drop or click to browse)
3. Watch for the following:
   - GCP processing starts (blue progress indicator)
   - Anomaly detection starts in parallel (purple progress indicator)
   - Chat messages appear with results
   - Notifications appear in the top-right corner

## Expected Behavior

### Normal Flow
1. **Video Upload**: User uploads a video
2. **Parallel Processing**: 
   - GCP Video Intelligence API processes the video
   - Anomaly Detection API analyzes the video simultaneously
3. **Results Display**:
   - Anomaly detection results appear in chat after GCP processing completes
   - Notification shows in top-right corner
   - Processing indicators update to show completion

### Mock API Responses
The mock API randomly returns one of these scenarios:
- ✅ **Normal Video**: "Video appears normal with no anomalies detected"
- ⚠️ **Anomaly Detected**: "Video appears to contain unusual or potentially concerning content"
- 🔍 **Analysis Complete**: Various response formats to test different scenarios

## Testing Scenarios

### Scenario 1: Successful Processing
**Expected Result**: Both GCP and anomaly detection complete successfully
- Upload any video file
- Wait for processing to complete
- Verify both results appear in chat
- Check that notification appears

### Scenario 2: Anomaly Detection Service Unavailable
**Test Steps**:
1. Stop the mock anomaly detection service (Ctrl+C)
2. Upload a video
3. **Expected Result**: 
   - GCP processing continues normally
   - Error message appears: "Anomaly Detection Failed: Unable to analyze video for anomalies"
   - Red notification shows service unavailable

### Scenario 3: Different Response Formats
The mock API tests various response formats:
- `{"prediction": 0}` - Numeric format (normal)
- `{"prediction": 1}` - Numeric format (anomaly)
- `{"result": "normal"}` - String format (normal)
- `{"result": "anomaly detected"}` - String format (anomaly)

### Scenario 4: Network Issues
**Test Steps**:
1. Start both services
2. Upload a video
3. Quickly stop the anomaly detection service during processing
4. **Expected Result**: Graceful error handling with user-friendly message

## Verification Checklist

### ✅ Frontend Integration
- [ ] Video upload triggers both APIs
- [ ] Progress indicators show for both processes
- [ ] Chat messages display anomaly results
- [ ] Notifications appear in top-right corner
- [ ] Error handling works when API is unavailable
- [ ] Timestamps in chat are clickable
- [ ] UI updates correctly based on processing state

### ✅ API Integration
- [ ] POST request sent to `http://localhost:8000/predict_video_with_npy`
- [ ] File parameter named `file` is included
- [ ] Response is properly parsed
- [ ] Different response formats are handled
- [ ] Network errors are caught and handled
- [ ] CORS headers allow cross-origin requests

### ✅ User Experience
- [ ] Clear visual feedback during processing
- [ ] Appropriate messages for different outcomes
- [ ] Non-blocking UI (user can interact while processing)
- [ ] Consistent styling with existing design
- [ ] Accessible notifications and indicators

## Debugging

### Browser Developer Tools
1. **Open Developer Tools** (F12)
2. **Console Tab**: Look for:
   - "Anomaly detection response:" logs
   - Any JavaScript errors
   - Network request details

3. **Network Tab**: Verify:
   - POST request to `/predict_video_with_npy`
   - Request includes file data
   - Response status and content

### Common Issues and Solutions

#### Issue: "CORS Error"
**Solution**: Ensure the mock API is running with CORS enabled
```bash
pip install flask-cors
python test_anomaly_integration.py
```

#### Issue: "Network Error" or "Failed to fetch"
**Possible Causes**:
- Anomaly detection service not running
- Wrong port (should be 8000)
- Firewall blocking requests

**Solution**: 
1. Check if service is running: `http://localhost:8000/health`
2. Verify port in browser network tab
3. Check firewall settings

#### Issue: "No response from anomaly detection"
**Debug Steps**:
1. Check mock API console for incoming requests
2. Verify file is being sent correctly
3. Check response format in network tab

#### Issue: "Results not showing in chat"
**Possible Causes**:
- JavaScript errors preventing message display
- Response parsing issues
- Timing issues with GCP processing

**Solution**:
1. Check browser console for errors
2. Verify response format matches expected structure
3. Test with GCP processing disabled

## Advanced Testing

### Custom Response Testing
Modify `test_anomaly_integration.py` to return specific responses:

```python
# Force anomaly detection
@app.route('/predict_video_with_npy', methods=['POST'])
def predict_video():
    return jsonify({"prediction": 1, "confidence": 0.95})

# Force normal detection
@app.route('/predict_video_with_npy', methods=['POST'])
def predict_video():
    return jsonify({"prediction": 0, "confidence": 0.98})

# Force error
@app.route('/predict_video_with_npy', methods=['POST'])
def predict_video():
    return jsonify({"error": "Processing failed"}), 500
```

### Performance Testing
1. **Large File Upload**: Test with large video files (>50MB)
2. **Multiple Uploads**: Upload several videos in sequence
3. **Concurrent Users**: Open multiple browser tabs and upload simultaneously

### Integration with Real API
When ready to test with your actual anomaly detection service:

1. **Update Endpoint**: Change the URL in `index.html`:
   ```javascript
   const anomalyDetection = fetch('http://your-actual-api:port/predict_video_with_npy', {
   ```

2. **Verify Response Format**: Ensure your API returns responses in the expected format
3. **Test Authentication**: Add any required headers or authentication
4. **Monitor Performance**: Check response times and error rates

## Troubleshooting Guide

### Step-by-Step Debugging

1. **Verify Services Are Running**:
   ```bash
   # Check main app
   curl http://localhost:5000
   
   # Check anomaly detection mock
   curl http://localhost:8000/health
   ```

2. **Test API Directly**:
   ```bash
   # Test with curl (replace with actual video file)
   curl -X POST -F "file=@test_video.mp4" http://localhost:8000/predict_video_with_npy
   ```

3. **Check Browser Network Tab**:
   - Look for requests to both `/api/upload-video` and `/predict_video_with_npy`
   - Verify response status codes (200 = success)
   - Check response content

4. **Monitor Console Logs**:
   - Browser console for frontend errors
   - Python console for backend errors
   - Mock API console for request processing

### Getting Help

If you encounter issues:

1. **Check the logs** in both browser console and Python console
2. **Verify the setup** by following this testing guide step by step
3. **Test with the mock API first** before using your real anomaly detection service
4. **Check network connectivity** between services
5. **Verify file formats** are supported by both APIs

## Success Criteria

The integration is working correctly when:

✅ **Upload Process**:
- Video uploads successfully trigger both APIs
- Progress indicators show appropriate states
- No JavaScript errors in console

✅ **Results Display**:
- Anomaly detection results appear in chat
- Notifications show in top-right corner
- Messages are properly formatted and readable

✅ **Error Handling**:
- Service unavailable scenarios are handled gracefully
- User receives clear feedback about any issues
- Application continues to function even if anomaly detection fails

✅ **User Experience**:
- Interface remains responsive during processing
- Visual feedback is clear and informative
- Results are easy to understand and act upon