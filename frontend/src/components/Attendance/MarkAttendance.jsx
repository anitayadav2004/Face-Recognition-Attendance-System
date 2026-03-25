import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import attendanceService from '../../services/attendanceService';
import classService from '../../services/classService';
import studentService from '../../services/studentService';
import {
  Camera, PlayCircle, StopCircle, Users, CheckCircle,
  XCircle, Clock, AlertCircle, Zap, RefreshCw
} from 'lucide-react';

const MarkAttendance = () => {
  const [classes, setClasses] = useState([]);
  const [selectedClass, setSelectedClass] = useState('');
  const [activeSession, setActiveSession] = useState(null);
  const [isCapturing, setIsCapturing] = useState(false);
  const [recognitionResult, setRecognitionResult] = useState(null);
  const [attendances, setAttendances] = useState([]);
  const [sessionStats, setSessionStats] = useState({
    total: 0,
    present: 0,
    absent: 0,
    late: 0
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [continuousMode, setContinuousMode] = useState(false);
  
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const intervalRef = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    loadClasses();
    return () => {
      stopCamera();
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);

  useEffect(() => {
    if (activeSession) {
      loadSessionAttendances();
    }
  }, [activeSession]);

  const loadClasses = async () => {
    try {
      const data = await classService.getClasses();
      setClasses(data);
    } catch (error) {
      console.error('Failed to load classes:', error);
    }
  };

  const startSession = async () => {
    if (!selectedClass) {
      setError('Please select a class');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const active = await attendanceService.getActiveSessions(selectedClass);

      if (active && active.length > 0) {
        setActiveSession(active[0]);

        setActiveSession(session);

        setSessionStats({
          total: session.total_students,
          present: session.present_count,
          absent: session.absent_count,
          late: session.late_count
        });
        return;
      }

      const session = await attendanceService.createSession({
        class_id: parseInt(selectedClass),
        session_name: `Attendance - ${new Date().toLocaleString()}`,
      });

      setActiveSession(session);
      setSessionStats({
        total: session.total_students,
        present: session.present_count,
        absent: session.absent_count,
        late: session.late_count
      });
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start session');
    } finally {
      setLoading(false);
    }
  };

  const endSession = async () => {
    if (!activeSession) return;

    if (window.confirm('Are you sure you want to end this session? All unmarked students will be marked absent.')) {
      try {
        await attendanceService.endSession(activeSession.id);
        setActiveSession(null);
        setAttendances([]);
        stopCamera();
        setContinuousMode(false);
      } catch (err) {
        setError('Failed to end session');
      }
    }
  };

  const startCamera = async () => {
    console.log("1. Requesting camera...");

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { 
          width: { ideal: 1280 },
          height: { ideal: 720 }
        } 
      });
      console.log("2. Got stream:", stream);

      if (!videoRef.current) {
        console.error("Video ref not available");
        return;
      }
      console.log("3. ✅ Video ref exists");

      // Set stream to video element
      videoRef.current.srcObject = stream;
      streamRef.current = stream;

      // IMPORTANT: Set these properties
      videoRef.current.muted = true;
      videoRef.current.playsInline = true;

      // Wait for video to be ready before showing controls
      videoRef.current.onloadedmetadata = () => {
        videoRef.current.play()
          .then(() => {
            console.log("Camera started:", videoRef.current.videoWidth, "x", videoRef.current.videoHeight);
            setIsCapturing(true); // ✅ Set AFTER video is playing
          })
          .catch((err) => {
            console.error("Play error:", err);
            setError("Failed to play video stream");
          });
      };

    } catch (err) {
      console.error("Camera access error:", err);
      setError("Failed to access camera. Please allow camera permissions.");
    }
  };




  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    setIsCapturing(false);
    
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  const captureAndRecognize = async () => {
    if (!videoRef.current || !activeSession) return;

    if (
      videoRef.current.videoWidth === 0 ||
      videoRef.current.videoHeight === 0
    ) {
      console.warn("Video not ready yet");
      return;
    }


    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0);
    
    canvas.toBlob(async (blob) => {
      try {
        const file = new File([blob], `capture_${Date.now()}.jpg`, { type: 'image/jpeg' });
        const result = await attendanceService.recognizeAndMark(activeSession.id, file);
        
        setRecognitionResult(result);
        
        // Auto-clear result after 3 seconds
        setTimeout(() => setRecognitionResult(null), 3000);
        
        // Reload attendances if marked
        if (result.is_match && !result.already_marked) {
          loadSessionAttendances();
        }
      } catch (err) {
        console.error('Recognition error:', err);
      }
    }, 'image/jpeg', 0.95);
  };

  const toggleContinuousMode = () => {
    if (continuousMode) {
      // Stop continuous mode
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
        intervalRef.current = null;
      }
      setContinuousMode(false);
    } else {
      // Start continuous mode (capture every 2 seconds)
      setContinuousMode(true);
      intervalRef.current = setInterval(() => {
        captureAndRecognize();
      }, 2000);
    }
  };

  const loadSessionAttendances = async () => {
    if (!activeSession) return;

    try {
      const data = await attendanceService.getSessionAttendances(activeSession.id);
      setAttendances(data);
      
      // Update stats
      const present = data.filter(a => a.status === 'present').length;
      const late = data.filter(a => a.status === 'late').length;
      
      setSessionStats(prev => ({
        ...prev,
        present,
        late,
        absent: prev.total - present - late
      }));
    } catch (error) {
      console.error('Failed to load attendances:', error);
    }
  };

  const manualMarkAttendance = async (studentId, status) => {
    try {
      await attendanceService.markAttendance({
        session_id: activeSession.id,
        student_id: studentId,
        status: status,
        is_manual: true
      });
      
      loadSessionAttendances();
    } catch (err) {
      alert('Failed to mark attendance');
    }
  };

  return (
    <div className="p-6">
      <h1 className="text-3xl font-bold text-gray-800 mb-6">Mark Attendance</h1>

      {error && (
        <div className="mb-4 p-3 bg-red-100 border border-red-400 text-red-700 rounded flex items-center gap-2">
          <AlertCircle size={20} />
          {error}
        </div>
      )}

      {/* Session Setup */}
      {!activeSession ? (
        <div className="bg-white rounded-lg shadow p-6 max-w-md">
          <h2 className="text-xl font-semibold mb-4">Start Attendance Session</h2>
          
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Select Class
            </label>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Choose a class...</option>
              {classes.map(cls => (
                <option key={cls.id} value={cls.id}>
                  {cls.name} {cls.section && `- ${cls.section}`} ({cls.student_count} students)
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={startSession}
            disabled={loading || !selectedClass}
            className="w-full flex items-center justify-center gap-2 bg-green-600 text-white py-2 rounded-lg hover:bg-green-700 disabled:opacity-50"
          >
            <PlayCircle size={20} />
            {loading ? 'Starting...' : 'Start Session'}
          </button>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Session Stats */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-lg shadow p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-sm">Total Students</p>
                  <p className="text-3xl font-bold text-gray-800">{sessionStats.total}</p>
                </div>
                <Users className="text-blue-500" size={40} />
              </div>
            </div>

            <div className="bg-white rounded-lg shadow p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-sm">Present</p>
                  <p className="text-3xl font-bold text-green-600">{sessionStats.present}</p>
                </div>
                <CheckCircle className="text-green-500" size={40} />
              </div>
            </div>

            <div className="bg-white rounded-lg shadow p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-sm">Late</p>
                  <p className="text-3xl font-bold text-yellow-600">{sessionStats.late}</p>
                </div>
                <Clock className="text-yellow-500" size={40} />
              </div>
            </div>

            <div className="bg-white rounded-lg shadow p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-sm">Absent</p>
                  <p className="text-3xl font-bold text-red-600">{sessionStats.absent}</p>
                </div>
                <XCircle className="text-red-500" size={40} />
              </div>
            </div>
          </div>

          {/* Camera and Recognition */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Camera Section */}
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-semibold">Face Recognition Camera</h2>
                <button
                  onClick={endSession}
                  className="flex items-center gap-2 bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700"
                >
                  <StopCircle size={20} />
                  End Session
                </button>
              </div>

              {/* Always render video, just hide it */}
              <div className={isCapturing ? 'block' : 'hidden'}>
                <video
                  ref={videoRef}
                  autoPlay={false}
                  playsInline
                  muted
                  className="w-full h-[320px] object-cover rounded-lg border-2 border-gray-300 mb-4 bg-black"
                />

                <div className="flex gap-3">
                  <button
                    onClick={captureAndRecognize}
                    className="flex-1 flex items-center justify-center gap-2 bg-green-600 text-white py-2 rounded-lg hover:bg-green-700"
                  >
                    <Camera size={20} />
                    Capture & Recognize
                  </button>

                  <button
                    onClick={toggleContinuousMode}
                    className={`flex-1 flex items-center justify-center gap-2 py-2 rounded-lg ${
                      continuousMode
                        ? 'bg-yellow-600 hover:bg-yellow-700 text-white'
                        : 'bg-purple-600 hover:bg-purple-700 text-white'
                    }`}
                  >
                    {continuousMode ? <StopCircle size={20} /> : <Zap size={20} />}
                    {continuousMode ? 'Stop Auto' : 'Auto Mode'}
                  </button>

                  <button
                    onClick={stopCamera}
                    className="px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700"
                  >
                    Stop
                  </button>
                </div>
              </div>

              {/* Show button when not capturing */}
              {!isCapturing && (
                <div className="text-center py-12">
                  <Camera size={64} className="mx-auto text-gray-400 mb-4" />
                  <button
                    onClick={startCamera}
                    className="bg-blue-600 text-white px-6 py-3 rounded-lg hover:bg-blue-700"
                  >
                    Start Camera
                  </button>
                </div>
              )}

              {/* Recognition Result */}
              {recognitionResult && (
                <div className={`mt-4 p-4 rounded-lg border-2 ${
                  recognitionResult.is_match && !recognitionResult.already_marked
                    ? 'bg-green-100 border-green-500'
                    : recognitionResult.already_marked
                    ? 'bg-yellow-100 border-yellow-500'
                    : 'bg-red-100 border-red-500'
                }`}>
                  <div className="flex items-center gap-3">
                    {recognitionResult.is_match && !recognitionResult.already_marked ? (
                      <CheckCircle className="text-green-600" size={32} />
                    ) : recognitionResult.already_marked ? (
                      <AlertCircle className="text-yellow-600" size={32} />
                    ) : (
                      <XCircle className="text-red-600" size={32} />
                    )}
                    <div>
                      {recognitionResult.student_name && (
                        <p className="font-bold text-lg">{recognitionResult.student_name}</p>
                      )}
                      {recognitionResult.roll_number && (
                        <p className="text-sm text-gray-600">{recognitionResult.roll_number}</p>
                      )}
                      <p className="text-sm mt-1">{recognitionResult.message}</p>
                      <p className="text-xs text-gray-500">
                        Confidence: {recognitionResult.confidence.toFixed(1)}%
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Attendance List */}
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-semibold">Today's Attendance</h2>
                <button
                  onClick={loadSessionAttendances}
                  className="text-blue-600 hover:text-blue-800"
                >
                  <RefreshCw size={20} />
                </button>
              </div>

              <div className="max-h-96 overflow-y-auto">
                {attendances.length === 0 ? (
                  <p className="text-center text-gray-500 py-8">
                    No attendance marked yet
                  </p>
                ) : (
                  <div className="space-y-2">
                    {attendances.map((att) => (
                      <div
                        key={att.id}
                        className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                      >
                        <div>
                          <p className="font-semibold">{att.student_name}</p>
                          <p className="text-sm text-gray-600">{att.roll_number}</p>
                          <p className="text-xs text-gray-500">
                            {new Date(att.marked_at).toLocaleTimeString()}
                            {att.is_manual && ' (Manual)'}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          {att.confidence_score && (
                            <span className="text-xs text-gray-500">
                              {att.confidence_score.toFixed(1)}%
                            </span>
                          )}
                          <span className={`px-3 py-1 rounded-full text-sm ${
                            att.status === 'present'
                              ? 'bg-green-100 text-green-800'
                              : att.status === 'late'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-red-100 text-red-800'
                          }`}>
                            {att.status}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default MarkAttendance;