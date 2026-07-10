import apiClient from "./client";

export interface Employee {
  id: string;
  name: string;
  job_title: string;
  daily_rate: number;
  monthly_salary: number;
  salary_type: string;
  phone: string;
  factory: string;
}

export interface AttendanceRecord {
  id: string;
  employee_id: string;
  date: string;
  status: string;
  ot_hours: number;
  advance: number;
}

export interface PayrollEntry {
  employee_id: string;
  employee_name: string;
  job_title: string;
  salary_type: string;
  daily_rate: number;
  monthly_salary: number;
  total_days: number;
  present: number;
  vacation: number;
  late: number;
  absent: number;
  ot_hours: number;
  advances: number;
  base_salary: number;
  ot_pay: number;
  net_salary: number;
}

export const hrApi = {
  listEmployees: async (factory_name: string = ""): Promise<Employee[]> => {
    const res = await apiClient.get(`/api/hr/employees?factory_name=${encodeURIComponent(factory_name)}`);
    return res.data.employees;
  },

  addEmployee: async (data: {
    name: string;
    job_title: string;
    daily_rate: number;
    monthly_salary: number;
    salary_type: string;
    phone: string;
    factory_name: string;
  }) => {
    const res = await apiClient.post("/api/hr/employees", data);
    return res.data;
  },

  deleteEmployee: async (id: string) => {
    const res = await apiClient.delete(`/api/hr/employees/${id}`);
    return res.data;
  },

  saveAttendance: async (records: Array<{
    employee_id: string;
    date: string;
    status: string;
    ot_hours: number;
    advance_amount: number;
  }>) => {
    const res = await apiClient.post("/api/hr/attendance", { records });
    return res.data;
  },

  getAttendance: async (date: string): Promise<AttendanceRecord[]> => {
    const res = await apiClient.get(`/api/hr/attendance?date=${date}`);
    return res.data.records;
  },

  getPayroll: async (year: number, month: number, factory_name: string = ""): Promise<PayrollEntry[]> => {
    const res = await apiClient.get(`/api/hr/payroll/${year}/${month}?factory_name=${encodeURIComponent(factory_name)}`);
    return res.data.payroll;
  },
};
