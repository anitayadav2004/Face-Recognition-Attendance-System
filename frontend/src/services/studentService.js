import api from './api';

const studentService = {
  // Get all students
  async getStudents(params = {}) {
    const { skip = 0, limit = 100, class_id, search } = params;
    const queryParams = new URLSearchParams({
      skip: skip.toString(),
      limit: limit.toString(),
    });
    
    if (class_id) queryParams.append('class_id', class_id);
    if (search) queryParams.append('search', search);
    
    const response = await api.get(`/students?${queryParams}`);
    return response.data;
  },

  // Get student by ID
  async getStudent(id) {
    const response = await api.get(`/students/${id}`);
    return response.data;
  },

  // Create student
  async createStudent(studentData) {
    const response = await api.post('/students/', studentData);
    return response.data;
  },

  // Update student
  async updateStudent(id, studentData) {
    const response = await api.put(`/students/${id}`, studentData);
    return response.data;
  },

  // Delete student
  async deleteStudent(id) {
    const response = await api.delete(`/students/${id}`);
    return response.data;
  },

  // Enroll face with multiple photos
  async enrollFace(studentId, files) {
    const formData = new FormData();
    files.forEach(file => {
      formData.append('files', file);
    });
    
    const response = await api.post(`/students/${studentId}/enroll-face`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  // Delete face data
  async deleteFaceData(studentId) {
    const response = await api.delete(`/students/${studentId}/face-data`);
    return response.data;
  },

  // Bulk create students
  async bulkCreate(students) {
    const response = await api.post('/students/bulk-create', { students });
    return response.data;
  },
};

export default studentService;