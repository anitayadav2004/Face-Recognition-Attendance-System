import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/Auth/ProtectedRoute';
import Login from './components/Auth/Login';
import Register from './components/Auth/Register';
import Dashboard from './components/Dashboard/Dashboard';
import EnhancedDashboard from './components/Dashboard/EnhancedDashboard';
import Layout from './components/Layout/Layout';
import StudentList from './components/Students/StudentList';
import AddStudent from './components/Students/AddStudent';
import EnrollFace from './components/Students/EnrollFace';
import MarkAttendance from './components/Attendance/MarkAttendance';
import AttendanceReport from './components/Attendance/AttendanceReport';

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<EnhancedDashboard />} />
            <Route path="students" element={<StudentList />} />
            <Route path="students/add" element={<AddStudent />} />
            <Route path="students/:studentId/edit" element={<AddStudent />} />
            <Route path="students/:studentId/enroll" element={<EnrollFace />} />
            <Route path="attendance/mark" element={<MarkAttendance />} />
            <Route path="attendance/reports" element={<AttendanceReport />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;