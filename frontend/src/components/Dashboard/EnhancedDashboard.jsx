import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import dashboardService from '../../services/dashboardService';
import classService from '../../services/classService';
import {
  Users, TrendingUp, TrendingDown, Calendar,
  CheckCircle, XCircle, Clock, Bell, Download,
  AlertTriangle, BarChart3, Activity
} from 'lucide-react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js';
import { Line, Bar, Doughnut } from 'react-chartjs-2';

// Register ChartJS components
ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

const EnhancedDashboard = () => {
  const [stats, setStats] = useState(null);
  const [classes, setClasses] = useState([]);
  const [selectedClass, setSelectedClass] = useState('');
  const [classTrend, setClassTrend] = useState(null);
  const [studentPerformance, setStudentPerformance] = useState([]);
  const [lowAttendanceAlerts, setLowAttendanceAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (selectedClass) {
      loadClassTrend(selectedClass);
    }
  }, [selectedClass]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsData, classesData, performanceData, alertsData] = await Promise.all([
        dashboardService.getStats(),
        classService.getClasses(),
        dashboardService.getStudentPerformance(null, 10),
        dashboardService.getLowAttendanceAlerts(75, 30)
      ]);

      setStats(statsData);
      setClasses(classesData);
      setStudentPerformance(performanceData);
      setLowAttendanceAlerts(alertsData);

      if (classesData.length > 0) {
        setSelectedClass(classesData[0].id);
      }
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadClassTrend = async (classId) => {
    try {
      const data = await dashboardService.getClassTrend(classId, 30);
      setClassTrend(data);
    } catch (error) {
      console.error('Failed to load class trend:', error);
    }
  };

  if (loading || !stats) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  // Chart configurations
  const attendanceTrendData = classTrend ? {
    labels: classTrend.dates,
    datasets: [
      {
        label: 'Attendance %',
        data: classTrend.attendance_percentages,
        borderColor: 'rgb(59, 130, 246)',
        backgroundColor: 'rgba(59, 130, 246, 0.1)',
        fill: true,
        tension: 0.4
      }
    ]
  } : null;

  const performanceChartData = {
    labels: studentPerformance.slice(0, 5).map(s => s.name),
    datasets: [
      {
        label: 'Attendance %',
        data: studentPerformance.slice(0, 5).map(s => s.percentage),
        backgroundColor: [
          'rgba(34, 197, 94, 0.8)',
          'rgba(59, 130, 246, 0.8)',
          'rgba(168, 85, 247, 0.8)',
          'rgba(251, 146, 60, 0.8)',
          'rgba(239, 68, 68, 0.8)',
        ],
      }
    ]
  };

  const attendancePieData = {
    labels: ['Present', 'Absent'],
    datasets: [
      {
        data: [stats.students_present_today, stats.students_absent_today],
        backgroundColor: ['rgba(34, 197, 94, 0.8)', 'rgba(239, 68, 68, 0.8)'],
      }
    ]
  };

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-800">Dashboard</h1>
          <p className="text-gray-600 mt-1">Overview of attendance statistics</p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => navigate('/attendance/mark')}
            className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
          >
            <Activity size={20} />
            Mark Attendance
          </button>
          <button
            onClick={() => navigate('/attendance/reports')}
            className="flex items-center gap-2 bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700"
          >
            <BarChart3 size={20} />
            View Reports
          </button>
        </div>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-500 text-sm">Total Students</p>
              <p className="text-3xl font-bold text-gray-800">{stats.total_students}</p>
              <p className="text-sm text-gray-600 mt-1">{stats.total_classes} classes</p>
            </div>
            <Users className="text-blue-500" size={48} />
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-500 text-sm">Present Today</p>
              <p className="text-3xl font-bold text-green-600">{stats.students_present_today}</p>
              <p className="text-sm text-green-600 mt-1">{stats.average_attendance_today}% rate</p>
            </div>
            <CheckCircle className="text-green-500" size={48} />
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-500 text-sm">Absent Today</p>
              <p className="text-3xl font-bold text-red-600">{stats.students_absent_today}</p>
              <p className="text-sm text-red-600 mt-1">Needs attention</p>
            </div>
            <XCircle className="text-red-500" size={48} />
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-500 text-sm">Sessions Today</p>
              <p className="text-3xl font-bold text-purple-600">{stats.total_sessions_today}</p>
              <p className="text-sm text-gray-600 mt-1">{stats.total_sessions_this_month} this month</p>
            </div>
            <Calendar className="text-purple-500" size={48} />
          </div>
        </div>
      </div>

      {/* Attendance Trends */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold">Attendance Trend (30 Days)</h2>
            <select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
            >
              {classes.map(cls => (
                <option key={cls.id} value={cls.id}>
                  {cls.name} {cls.section && `- ${cls.section}`}
                </option>
              ))}
            </select>
          </div>
          
          {attendanceTrendData && (
            <Line
              data={attendanceTrendData}
              options={{
                responsive: true,
                maintainAspectRatio: true,
                scales: {
                  y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                      callback: (value) => value + '%'
                    }
                  }
                },
                plugins: {
                  legend: {
                    display: false
                  }
                }
              }}
            />
          )}
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">Today's Overview</h2>
          <Doughnut
            data={attendancePieData}
            options={{
              responsive: true,
              maintainAspectRatio: true,
              plugins: {
                legend: {
                  position: 'bottom'
                }
              }
            }}
          />
          <div className="mt-4 space-y-2">
            <div className="flex justify-between">
              <span className="text-gray-600">Week Average:</span>
              <span className="font-semibold">{stats.average_attendance_week}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Month Average:</span>
              <span className="font-semibold">{stats.average_attendance_month}%</span>
            </div>
          </div>
        </div>
      </div>

      {/* Performance and Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Performers */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <TrendingUp className="text-green-600" size={24} />
            Top Performers
          </h2>
          <div className="space-y-3">
            {studentPerformance.slice(0, 5).map((student, index) => (
              <div key={student.student_id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 bg-blue-100 rounded-full flex items-center justify-center font-bold text-blue-600">
                    {index + 1}
                  </div>
                  <div>
                    <p className="font-semibold">{student.name}</p>
                    <p className="text-sm text-gray-600">{student.roll_number}</p>
                  </div>
                </div>
                <div className="text-right">
                  <p className="font-bold text-green-600">{student.percentage}%</p>
                  <p className="text-xs text-gray-500">{student.present}/{student.total_sessions}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Low Attendance Alerts */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <AlertTriangle className="text-red-600" size={24} />
            Low Attendance Alerts
          </h2>
          <div className="space-y-3">
            {lowAttendanceAlerts.length === 0 ? (
              <p className="text-center text-gray-500 py-8">
                No low attendance alerts 🎉
              </p>
            ) : (
              lowAttendanceAlerts.slice(0, 5).map((alert) => (
                <div key={alert.student_id} className="p-3 bg-red-50 border border-red-200 rounded-lg">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-gray-800">{alert.name}</p>
                      <p className="text-sm text-gray-600">{alert.roll_number} - {alert.class_name}</p>
                    </div>
                    <div className="text-right">
                      <p className="font-bold text-red-600">{alert.attendance_percentage}%</p>
                      <p className="text-xs text-gray-600">{alert.absent_days} absent</p>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default EnhancedDashboard;