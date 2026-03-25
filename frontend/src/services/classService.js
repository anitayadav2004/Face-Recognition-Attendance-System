import api from './api';

const classService = {
  async getClasses() {
    const response = await api.get('/classes/');
    return response.data;
  },

  async getClass(id) {
    const response = await api.get(`/classes/${id}`);
    return response.data;
  },

  async createClass(classData) {
    const response = await api.post('/classes/', classData);
    return response.data;
  },

  async updateClass(id, classData) {
    const response = await api.put(`/classes/${id}`, classData);
    return response.data;
  },

  async deleteClass(id) {
    const response = await api.delete(`/classes/${id}`);
    return response.data;
  },
};

export default classService;