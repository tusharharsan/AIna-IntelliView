import os
import time
import json
import tempfile
from google.cloud import storage
from google.cloud import videointelligence
from typing import Optional, Tuple, Dict, Any, List
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GCPVideoProcessor:
    """
    Automated GCP Video Intelligence processing class
    Handles video upload to GCS bucket and processing with Video Intelligence API
    """
    
    def __init__(self, bucket_name: str, service_account_path: str):
        """
        Initialize GCP Video Processor
        
        Args:
            bucket_name: Name of the GCS bucket
            service_account_path: Path to service account JSON file
        """
        self.bucket_name = bucket_name
        self.service_account_path = service_account_path
        
        # Initialize clients
        try:
            self.storage_client = storage.Client.from_service_account_json(service_account_path)
            self.video_client = videointelligence.VideoIntelligenceServiceClient.from_service_account_file(
                service_account_path)
            logger.info("GCP clients initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize GCP clients: {e}")
            raise
        
        # Processing status tracking
        self.processing_status = {}
    
    def upload_video_to_gcs(self, source_file_path: str, destination_blob_name: Optional[str] = None) -> str:
        """
        Upload a video file to Google Cloud Storage
        
        Args:
            source_file_path: Local path to the video file
            destination_blob_name: Name for the file in GCS (optional, auto-generated if None)
        
        Returns:
            GCS URI of the uploaded file
        """
        try:
            # Generate unique destination name if not provided
            if destination_blob_name is None:
                timestamp = int(time.time())
                filename = os.path.basename(source_file_path)
                name, ext = os.path.splitext(filename)
                destination_blob_name = f"videos/{name}_{timestamp}{ext}"
            
            # Get the bucket
            bucket = self.storage_client.bucket(self.bucket_name)
            blob = bucket.blob(destination_blob_name)
            
            # Upload the file
            logger.info(f"Uploading {source_file_path} to gs://{self.bucket_name}/{destination_blob_name}")
            
            with open(source_file_path, 'rb') as f:
                blob.upload_from_file(f)
            
            logger.info("File uploaded successfully!")
            
            # Return the GCS URI
            gcs_uri = f"gs://{self.bucket_name}/{destination_blob_name}"
            return gcs_uri
            
        except Exception as e:
            logger.error(f"Error uploading video: {e}")
            raise
    
    def process_video_with_ai(self, gcs_uri: str) -> Tuple[str, str, object]:
        """
        Process video using Google Cloud Video Intelligence API
        
        Args:
            gcs_uri: GCS URI of the video file
        
        Returns:
            Tuple of (operation_name, output_uri, operation_object)
        """
        try:
            # Generate output URI with timestamp
            timestamp = int(time.time())
            output_uri = f"gs://{self.bucket_name}/analysis/analysis-{timestamp}.json"
            
            # Configure features to analyze
            features = [
                videointelligence.Feature.OBJECT_TRACKING,
                videointelligence.Feature.LABEL_DETECTION,
                videointelligence.Feature.SPEECH_TRANSCRIPTION,
                videointelligence.Feature.FACE_DETECTION,
                videointelligence.Feature.PERSON_DETECTION,
                videointelligence.Feature.TEXT_DETECTION,
                videointelligence.Feature.LOGO_RECOGNITION,
                videointelligence.Feature.EXPLICIT_CONTENT_DETECTION,
                videointelligence.Feature.SHOT_CHANGE_DETECTION,
            ]
            
            # Configure speech transcription
            transcript_config = videointelligence.SpeechTranscriptionConfig(
                language_code="en-US", 
                enable_automatic_punctuation=True
            )
            
            # Configure person detection
            person_config = videointelligence.PersonDetectionConfig(
                include_bounding_boxes=True,
                include_attributes=False,
                include_pose_landmarks=True,
            )
            
            # Configure face detection
            face_config = videointelligence.FaceDetectionConfig(
                include_bounding_boxes=True, 
                include_attributes=True
            )
            
            # Set up video context
            video_context = videointelligence.VideoContext(
                speech_transcription_config=transcript_config,
                person_detection_config=person_config,
                face_detection_config=face_config
            )
            
            # Start the analysis
            logger.info(f"Starting analysis of {gcs_uri}")
            operation = self.video_client.annotate_video(
                request={
                    "features": features,
                    "input_uri": gcs_uri,
                    "output_uri": output_uri,
                    "video_context": video_context
                }
            )
            
            logger.info(f"Processing video... Operation: {operation.operation.name}")
            
            return operation.operation.name, output_uri, operation
            
        except Exception as e:
            logger.error(f"Error starting video processing: {e}")
            raise
    
    def wait_for_processing(self, operation, timeout: int = 1800) -> bool:
        """
        Wait for video processing to complete
        
        Args:
            operation: The operation object returned from annotate_video
            timeout: Maximum time to wait in seconds (default 30 minutes)
        
        Returns:
            True if processing completed successfully, False otherwise
        """
        try:
            logger.info(f"Waiting for processing to complete: {operation.operation.name}")
            
            # Use the operation.result() method which is more reliable
            logger.info("Processing video...")
            result = operation.result(timeout=timeout)
            
            logger.info("Processing completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error waiting for processing: {e}")
            return False
    
    def download_analysis_result(self, output_uri: str, local_path: Optional[str] = None) -> str:
        """
        Download analysis result from GCS
        
        Args:
            output_uri: GCS URI of the analysis result
            local_path: Local path to save the file (optional, temp file if None)
        
        Returns:
            Local path of the downloaded file
        """
        try:
            # Parse GCS URI
            if not output_uri.startswith('gs://'):
                raise ValueError("Invalid GCS URI")
            
            uri_parts = output_uri[5:].split('/', 1)  # Remove 'gs://' and split
            bucket_name = uri_parts[0]
            blob_name = uri_parts[1]
            
            # Generate local path if not provided
            if local_path is None:
                temp_dir = tempfile.gettempdir()
                filename = os.path.basename(blob_name)
                local_path = os.path.join(temp_dir, f"analysis_{int(time.time())}_{filename}")
            
            # Download the file
            bucket = self.storage_client.bucket(bucket_name)
            blob = bucket.blob(blob_name)
            
            logger.info(f"Downloading analysis result to {local_path}")
            blob.download_to_filename(local_path)
            
            logger.info("Analysis result downloaded successfully!")
            return local_path
            
        except Exception as e:
            logger.error(f"Error downloading analysis result: {e}")
            raise
    
    def process_video_complete(self, video_path: str, wait_for_completion: bool = True) -> Tuple[str, str, Optional[str]]:
        """
        Complete video processing pipeline: upload -> process -> download results
        
        Args:
            video_path: Local path to video file
            wait_for_completion: Whether to wait for processing to complete
        
        Returns:
            Tuple of (gcs_uri, output_uri, local_json_path)
            local_json_path will be None if wait_for_completion is False
        """
        try:
            # Step 1: Upload video to GCS
            gcs_uri = self.upload_video_to_gcs(video_path)
            
            # Step 2: Start processing
            operation_name, output_uri, operation = self.process_video_with_ai(gcs_uri)
            
            # Store processing status
            self.processing_status[operation_name] = {
                'gcs_uri': gcs_uri,
                'output_uri': output_uri,
                'status': 'processing',
                'start_time': time.time()
            }
            
            if not wait_for_completion:
                return gcs_uri, output_uri, None
            
            # Step 3: Wait for completion
            success = self.wait_for_processing(operation)
            
            if not success:
                self.processing_status[operation_name]['status'] = 'failed'
                raise Exception("Video processing failed or timed out")
            
            # Step 4: Download results
            local_json_path = self.download_analysis_result(output_uri)
            
            self.processing_status[operation_name]['status'] = 'completed'
            self.processing_status[operation_name]['local_json_path'] = local_json_path
            
            logger.info(f"Complete processing finished!")
            logger.info(f"Input video: {gcs_uri}")
            logger.info(f"Results: {output_uri}")
            logger.info(f"Local JSON: {local_json_path}")
            
            return gcs_uri, output_uri, local_json_path
            
        except Exception as e:
            logger.error(f"Error in complete video processing: {e}")
            raise
    
    def get_processing_status(self, operation_name: str) -> Dict[str, Any]:
        """
        Get processing status for an operation
        
        Args:
            operation_name: Name of the processing operation
        
        Returns:
            Dictionary with status information
        """
        if operation_name in self.processing_status:
            status = self.processing_status[operation_name].copy()
            
            # Check current operation status from GCP
            try:
                operation = self.video_client.transport.operations_client.get_operation(
                    name=operation_name
                )
                
                if operation.done:
                    if operation.error:
                        status['status'] = 'failed'
                        status['error'] = str(operation.error)
                    else:
                        status['status'] = 'completed'
                else:
                    status['status'] = 'processing'
                    
            except Exception as e:
                logger.error(f"Error checking operation status: {e}")
                status['status'] = 'unknown'
            
            return status
        
        return {'status': 'not_found'}
    
    def check_and_download_if_ready(self, operation_name: str) -> Optional[str]:
        """
        Check if processing is complete and download results if ready
        
        Args:
            operation_name: Name of the processing operation
        
        Returns:
            Local path to JSON file if ready, None otherwise
        """
        try:
            status = self.get_processing_status(operation_name)
            
            if status['status'] == 'completed' and 'local_json_path' not in status:
                # Download the results
                output_uri = status['output_uri']
                local_json_path = self.download_analysis_result(output_uri)
                
                # Update status
                self.processing_status[operation_name]['local_json_path'] = local_json_path
                
                return local_json_path
            elif status['status'] == 'completed' and 'local_json_path' in status:
                return status['local_json_path']
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking and downloading results: {e}")
            return None
    
    def list_analysis_files(self) -> List[Dict[str, Any]]:
        """
        List all analysis files in the GCS bucket
        
        Returns:
            List of dictionaries with file information (name, size, time_created)
        """
        try:
            bucket = self.storage_client.bucket(self.bucket_name)
            blobs = bucket.list_blobs(prefix='analysis/')
            
            files = []
            for blob in blobs:
                files.append({
                    'name': blob.name,
                    'size': blob.size,
                    'time_created': blob.time_created,
                    'updated': blob.updated
                })
            
            # Sort by creation time
            files.sort(key=lambda x: x['time_created'])
            return files
            
        except Exception as e:
            logger.error(f"Error listing analysis files: {e}")
            return []


def main():
    """
    Example usage of GCP Video Processor
    """
    # Configuration
    BUCKET_NAME = "objectdetection2234"
    SERVICE_ACCOUNT_PATH = "path/to/your/service-account.json"  # Update this path
    
    # Path to your local video file
    LOCAL_VIDEO_PATH = "path/to/your/video.mp4"  # Update this path
    
    try:
        # Initialize processor
        processor = GCPVideoProcessor(BUCKET_NAME, SERVICE_ACCOUNT_PATH)
        
        # Process video completely
        gcs_uri, output_uri, local_json_path = processor.process_video_complete(
            LOCAL_VIDEO_PATH, 
            wait_for_completion=True
        )
        
        print("\n" + "="*50)
        print("PROCESSING COMPLETE!")
        print(f"Input video: {gcs_uri}")
        print(f"Results: {output_uri}")
        print(f"Local JSON: {local_json_path}")
        print("="*50)
        
        # Load and preview the results
        if local_json_path and os.path.exists(local_json_path):
            with open(local_json_path, 'r') as f:
                analysis_data = json.load(f)
            
            print(f"\nAnalysis preview:")
            print(f"- Annotation results: {len(analysis_data.get('annotation_results', []))}")
            
            # Show detected features
            if analysis_data.get('annotation_results'):
                features = list(analysis_data['annotation_results'][0].keys())
                print(f"- Detected features: {features}")
        
    except Exception as e:
        print(f"An error occurred: {str(e)}")


if __name__ == "__main__":
    main()
