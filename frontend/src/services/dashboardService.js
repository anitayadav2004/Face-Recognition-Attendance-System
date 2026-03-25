import api from './api';

const dashboardService = {
  // Dashboard Stats
  async getStats() {
    const response = await api.get('/dashboard/stats');
    return response.data;
  },

  async getClassTrend(classId, days = 30) {
    const response = await api.get(`/dashboard/class-trend/${classId}?days=${days}`);
    return response.data;
  },

  async getStudentPerformance(classId = null, limit = 10) {
    const params = new URLSearchParams({ limit: limit.toString() });
    if (classId) params.append('class_id', classId);
    
    const response = await api.get(`/dashboard/student-performance?${params}`);
    return response.data;
  },

  async getAttendanceHeatmap(classId, days = 30) {
    const response = await api.get(`/dashboard/heatmap/${classId}?days=${days}`);
    return response.data;
  },

  async getLowAttendanceAlerts(threshold = 75, days = 30) {
    const response = await api.get(
      `/dashboard/low-attendance-alerts?threshold=${threshold}&days=${days}`
    );
    return response.data;
  },

  async getMonthlyReport(month, year, classId = null) {
    const params = new URLSearchParams({ month: month.toString(), year: year.toString() });
    if (classId) params.append('class_id', classId);
    
    const response = await api.get(`/dashboard/monthly-report?${params}`);
    return response.data;
  },

  async exportMonthlyReport(month, year, classId = null) {
    const params = new URLSearchParams({ month: month.toString(), year: year.toString() });
    if (classId) params.append('class_id', classId);
    
    const response = await api.get(`/dashboard/export-monthly-report?${params}`, {
      responseType: 'blob'
    });
    
    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `report_${year}_${month}.csv`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    
    return true;
  },

  // Notifications
  async getNotifications(unreadOnly = false) {
    const response = await api.get(`/dashboard/notifications?unread_only=${unreadOnly}`);
    return response.data;
  },

  async markNotificationRead(notificationId) {
    const response = await api.post(`/dashboard/notifications/${notificationId}/read`);
    return response.data;
  },

  async sendLowAttendanceAlerts(threshold = 75) {
    const response = await api.post(
      `/dashboard/send-low-attendance-alerts?threshold=${threshold}`
    );
    return response.data;
  },
};

export default dashboardService;