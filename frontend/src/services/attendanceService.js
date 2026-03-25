import api from './api';

const attendanceService = {
  // Session Management
  async createSession(sessionData) {
    const response = await api.post('/attendance/sessions/', sessionData);
    return response.data;
  },

  async getActiveSessions(classId = null) {
    const params = classId ? `?class_id=${classId}` : '';
    const response = await api.get(`/attendance/sessions/active${params}`);
    return response.data;
  },

  async endSession(sessionId) {
    const response = await api.post(`/attendance/sessions/${sessionId}/end`);
    return response.data;
  },

  // Attendance Marking
  async markAttendance(attendanceData) {
    const response = await api.post('/attendance/mark', attendanceData);
    return response.data;
  },

  async recognizeAndMark(sessionId, imageFile) {
    const formData = new FormData();
    formData.append('file', imageFile);
    
    const response = await api.post(
      `/attendance/recognize-and-mark?session_id=${sessionId}`,
      formData,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    
    return response.data;
  },

  // Reports
  async getSessionAttendances(sessionId) {
    const response = await api.get(`/attendance/sessions/${sessionId}/attendances`);
    return response.data;
  },

  async getAttendanceReport(reportData) {
    const response = await api.post('/attendance/reports', reportData);
    return response.data;
  },

  async getDailySummary(classId, targetDate) {
    const params = new URLSearchParams({ class_id: classId });
    if (targetDate) params.append('target_date', targetDate);
    
    const response = await api.get(`/attendance/daily-summary?${params}`);
    return response.data;
  },
};

export default attendanceService;