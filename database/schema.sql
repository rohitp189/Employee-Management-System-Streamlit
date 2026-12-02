-- Employee Management System schema (MySQL 8.0+ / MariaDB 10.4+)
--
-- Usage:
--   mysql -u root -p < database/schema.sql
--   mysql -u root -p EmployeeDBMS < database/seed.sql

CREATE DATABASE IF NOT EXISTS EmployeeDBMS
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE EmployeeDBMS;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS userlogin;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS assigned_project;
DROP TABLE IF EXISTS employee;
DROP TABLE IF EXISTS job;
DROP TABLE IF EXISTS department;
DROP TABLE IF EXISTS manager;
DROP TABLE IF EXISTS project;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE project (
  Project_id   INT UNSIGNED   NOT NULL,
  Project_name VARCHAR(255)   NOT NULL,
  Timespan     VARCHAR(255)   NOT NULL,
  Budget       DECIMAL(12, 2) NOT NULL,
  Status       VARCHAR(20)    NOT NULL DEFAULT 'Created',
  PRIMARY KEY (Project_id),
  CONSTRAINT chk_project_budget CHECK (Budget >= 0),
  CONSTRAINT chk_project_status CHECK (
    Status IN ('Created', 'In Progress', 'Completed', 'Delayed', 'Cancelled', 'On Hold')
  )
) ENGINE = InnoDB;

CREATE TABLE manager (
  Manager_id   INT          NOT NULL,
  Manager_name VARCHAR(255) NOT NULL,
  Project_id   INT UNSIGNED NULL,
  PRIMARY KEY (Manager_id),
  CONSTRAINT fk_manager_project FOREIGN KEY (Project_id)
    REFERENCES project (Project_id) ON DELETE SET NULL
) ENGINE = InnoDB;

CREATE TABLE department (
  Dept_id    INT          NOT NULL,
  Dept_name  VARCHAR(255) NOT NULL,
  Manager_id INT          NULL,
  PRIMARY KEY (Dept_id),
  UNIQUE KEY uq_department_name (Dept_name),
  CONSTRAINT fk_department_manager FOREIGN KEY (Manager_id)
    REFERENCES manager (Manager_id) ON DELETE SET NULL
) ENGINE = InnoDB;

CREATE TABLE job (
  Job_id    INT          NOT NULL,
  Job_desig VARCHAR(255) NOT NULL,
  Dept_id   INT          NOT NULL,
  PRIMARY KEY (Job_id),
  CONSTRAINT fk_job_department FOREIGN KEY (Dept_id)
    REFERENCES department (Dept_id)
) ENGINE = InnoDB;

CREATE TABLE employee (
  Emp_id     INT            NOT NULL,
  First_name VARCHAR(255)   NOT NULL,
  Last_name  VARCHAR(255)   NOT NULL,
  email      VARCHAR(255)   NOT NULL,
  DOB        DATE           NOT NULL,
  Gender     VARCHAR(10)    NOT NULL,
  mb_number  VARCHAR(15)    NOT NULL,
  Join_date  DATE           NOT NULL,
  Job_id     INT            NOT NULL,
  Dept_id    INT            NOT NULL,
  Salary     DECIMAL(10, 2) NOT NULL,
  PRIMARY KEY (Emp_id),
  UNIQUE KEY uq_employee_email (email),
  CONSTRAINT chk_employee_salary CHECK (Salary >= 0),
  CONSTRAINT fk_employee_job FOREIGN KEY (Job_id) REFERENCES job (Job_id),
  CONSTRAINT fk_employee_department FOREIGN KEY (Dept_id) REFERENCES department (Dept_id)
) ENGINE = InnoDB;

CREATE TABLE assigned_project (
  Emp_id     INT          NOT NULL,
  Job_id     INT          NOT NULL,
  Project_id INT UNSIGNED NOT NULL,
  Manager_id INT          NOT NULL,
  PRIMARY KEY (Emp_id, Project_id),
  CONSTRAINT fk_assigned_employee FOREIGN KEY (Emp_id)
    REFERENCES employee (Emp_id) ON DELETE CASCADE,
  CONSTRAINT fk_assigned_job FOREIGN KEY (Job_id) REFERENCES job (Job_id),
  CONSTRAINT fk_assigned_project FOREIGN KEY (Project_id)
    REFERENCES project (Project_id) ON DELETE CASCADE,
  CONSTRAINT fk_assigned_manager FOREIGN KEY (Manager_id) REFERENCES manager (Manager_id)
) ENGINE = InnoDB;

CREATE TABLE attendance (
  Emp_id INT         NOT NULL,
  Date   DATE        NOT NULL,
  Status VARCHAR(50) NOT NULL,
  PRIMARY KEY (Emp_id, Date),
  CONSTRAINT fk_attendance_employee FOREIGN KEY (Emp_id)
    REFERENCES employee (Emp_id) ON DELETE CASCADE,
  CONSTRAINT chk_attendance_status CHECK (
    Status IN ('Present', 'Absent', 'Personal Leave', 'Medical Leave', 'Business Trip')
  )
) ENGINE = InnoDB;

-- Login_type: 1 = HR, 2 = Manager, 3 = Employee.
-- Password holds a bcrypt hash. Emp_id / Manager_id link an account to the person it belongs to.
CREATE TABLE userlogin (
  User_id    INT          NOT NULL AUTO_INCREMENT,
  Username   VARCHAR(255) NOT NULL,
  Password   VARCHAR(255) NOT NULL,
  Login_type INT          NOT NULL,
  Emp_id     INT          NULL,
  Manager_id INT          NULL,
  PRIMARY KEY (User_id),
  UNIQUE KEY uq_userlogin_username (Username),
  CONSTRAINT chk_userlogin_type CHECK (Login_type IN (1, 2, 3)),
  CONSTRAINT fk_userlogin_employee FOREIGN KEY (Emp_id)
    REFERENCES employee (Emp_id) ON DELETE CASCADE,
  CONSTRAINT fk_userlogin_manager FOREIGN KEY (Manager_id)
    REFERENCES manager (Manager_id) ON DELETE CASCADE
) ENGINE = InnoDB;
