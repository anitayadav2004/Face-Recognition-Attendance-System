import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import studentService from '../../services/studentService';
import { 
  Camera, Upload, X, CheckCircle, ArrowLeft, 
  AlertCircle, Trash2 
} from 'lucide-react';

const EnrollFace = () => {
  const { studentId } = useParams();
  const [student, setStudent] = useState(null);
  const [capturedImages, setCapturedImages] = useState([]);
  const [isCapturing, setIsCapturing] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    loadStudent();
    return () => stopCamera();
  }, [studentId]);

  const loadStudent = async () => {
    try {
      const data = await studentService.getStudent(studentId);
      setStudent(data);
    } catch (error) {
      setError('Failed to load student');
    }
  };

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { width: 640, height: 480 } 
      });
      
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        streamRef.current = stream;
      }
      
      setIsCapturing(true);
    } catch (err) {
      setError('Failed to access camera. Please allow camera permissions.');
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    setIsCapturing(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;

    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0);
    
    canvas.toBlob(blob => {
      const file = new File([blob], `capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
      setCapturedImages(prev => [...prev, file]);
    }, 'image/jpeg', 0.95);
  };

  const handleFileUpload = (e) => {
    const files = Array.from(e.target.files);
    setCapturedImages(prev => [...prev, ...files]);
  };

  const removeImage = (index) => {
    setCapturedImages(prev => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    if (capturedImages.length < 3) {
      setError('Please capture or upload at least 3 images');
      return;
    }

    if (capturedImages.length > 10) {
      setError('Maximum 10 images allowed');
      return;
    }

    setLoading(true);
    setError('');
    setSuccess('');

    try {
      const result = await studentService.enrollFace(studentId, capturedImages);
      setSuccess(`Successfully enrolled ${result.faces_enrolled} face images!`);
      
      setTimeout(() => {
        navigate('/students');
      }, 2000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to enroll face');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <button
        onClick={() => navigate('/students')}
        className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-6"
      >
        <ArrowLeft size={20} />
        Back to Students
      </button>

      <div className="bg-white rounded-lg shadow p-6">
        <h1 className="text-2xl font-bold text-gray-800 mb-2">Face Enrollment</h1>
        {student && (
          <p className="text-gray-600 mb-6">
            Enrolling: <span className="font-semibold">{student.name}</span> 
            ({student.roll_number})
          </p>
        )}

        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded flex items-center gap-2">
            <AlertCircle size={20} />
            {error}
          </div>
        )}

        {success && (
          <div className="mb-4 p-3 bg-green-100 border border-green-400 text-green-700 rounded flex items-center gap-2">
            <CheckCircle size={20} />
            {success}
          </div>
        )}

        {/* Instructions */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <h3 className="font-semibold text-blue-900 mb-2">Instructions:</h3>
          <ul className="text-sm text-blue-800 space-y-1 list-disc list-inside">
            <li>Capture or upload 3-10 clear photos of the student's face</li>
            <li>Ensure good lighting and face is clearly visible</li>
            <li>Capture from different angles for better accuracy</li>
            <li>Remove glasses or masks if possible</li>
          </ul>
        </div>

        {/* Camera Section */}
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3">Capture Photos</h3>
          
          {!isCapturing ? (
            <button
              onClick={startCamera}
              className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
            >
              <Camera size={20} />
              Start Camera
            </button>
          ) : (
            <div>
              <video
                ref={videoRef}
                autoPlay
                playsInline
                className="w-full max-w-2xl rounded-lg border-2 border-gray-300 mb-3"
              />
              <div className="flex gap-3">
                <button
                  onClick={capturePhoto}
                  className="flex items-center gap-2 bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700"
                >
                  <Camera size={20} />
                  Capture Photo
                </button>
                <button
                  onClick={stopCamera}
                  className="flex items-center gap-2 bg-gray-600 text-white px-4 py-2 rounded-lg hover:bg-gray-700"
                >
                  <X size={20} />
                  Stop Camera
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Upload Section */}
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-3">Or Upload Photos</h3>
          <label className="items-center gap-2 bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700 cursor-pointer inline-flex">
            <Upload size={20} />
            Upload Images
            <input
              type="file"
              accept="image/*"
              multiple
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>
        </div>

        {/* Captured Images */}
        {capturedImages.length > 0 && (
          <div className="mb-6">
            <h3 className="text-lg font-semibold mb-3">
              Captured Images ({capturedImages.length}/10)
            </h3>
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
              {capturedImages.map((img, index) => (
                <div key={index} className="relative">
                  <img
                    src={URL.createObjectURL(img)}
                    alt={`Capture ${index + 1}`}
                    className="w-full h-32 object-cover rounded-lg border-2 border-gray-300"
                  />
                  <button
                    onClick={() => removeImage(index)}
                    className="absolute top-1 right-1 bg-red-600 text-white p-1 rounded-full hover:bg-red-700"
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Submit */}
        <button
          onClick={handleSubmit}
          disabled={loading || capturedImages.length < 3}
          className="w-full flex items-center justify-center gap-2 bg-green-600 text-white py-3 rounded-lg hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <CheckCircle size={20} />
          {loading ? 'Enrolling...' : 'Enroll Face'}
        </button>
      </div>
    </div>
  );
};

export default EnrollFace;