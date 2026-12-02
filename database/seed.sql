-- Sample data for the Employee Management System.
-- Run after schema.sql:  mysql -u root -p EmployeeDBMS < database/seed.sql
--
-- Demo accounts (passwords are stored as bcrypt hashes):
--   HR        hr1  / 123456
--   Manager   mr1  / 123456
--   Employee  emp1 / 123456

SET FOREIGN_KEY_CHECKS = 0;

INSERT INTO project (Project_id, Project_name, Timespan, Budget, Status) VALUES
  (2001, 'Project Alpha',   '6 months',  500000.00, 'Created'),
  (2002, 'Project Beta',    '12 months', 750000.00, 'Created'),
  (2003, 'Project Gamma',   '8 months',  600000.00, 'Created'),
  (2004, 'Project Delta',   '10 months', 650000.00, 'In Progress'),
  (2005, 'Project Epsilon', '4 months',  300000.00, 'In Progress'),
  (2006, 'Project Zeta',    '9 months',  700000.00, 'Completed'),
  (2007, 'Project Eta',     '5 months',  350000.00, 'In Progress'),
  (2008, 'Project Theta',   '11 months', 800000.00, 'Completed'),
  (2009, 'Project Iota',    '7 months',  550000.00, 'Completed'),
  (2010, 'Project Kappa',   '6 months',  400000.00, 'On Hold'),
  (2011, 'Python App',      '1 month',    12000.00, 'In Progress');

INSERT INTO manager (Manager_id, Manager_name, Project_id) VALUES
  (101, 'Alice White',  2001),
  (102, 'Bob Black',    2002),
  (103, 'Charlie Grey', 2003),
  (104, 'Diana Green',  2004),
  (105, 'Eve Brown',    2005),
  (106, 'Frank Blue',   2006),
  (107, 'Grace Pink',   2007),
  (108, 'Henry Purple', 2008),
  (109, 'Ivy Orange',   2009),
  (110, 'Jack Yellow',  2010);

INSERT INTO department (Dept_id, Dept_name, Manager_id) VALUES
  (1,   'HR',               101),
  (2,   'Finance',          102),
  (3,   'IT',               103),
  (4,   'Marketing',        104),
  (5,   'Sales',            105),
  (6,   'Operations',       106),
  (7,   'R&D',              107),
  (8,   'Customer Service', 108),
  (9,   'Legal',            109),
  (10,  'Admin',            110),
  (116, 'Management',       106);

INSERT INTO job (Job_id, Job_desig, Dept_id) VALUES
  (101, 'Software Engineer',        3),
  (102, 'Accountant',               2),
  (103, 'HR Manager',               1),
  (104, 'Marketing Specialist',     4),
  (105, 'Sales Executive',          5),
  (106, 'Operations Manager',       6),
  (107, 'Research Scientist',       7),
  (108, 'Customer Service Rep',     8),
  (109, 'Legal Advisor',            9),
  (110, 'Administrative Assistant', 10),
  (111, 'Decorator',                6);

INSERT INTO employee
  (Emp_id, First_name, Last_name, email, DOB, Gender, mb_number, Join_date, Job_id, Dept_id, Salary)
VALUES
  (1001, 'John',    'Doe',      'john.doe@example.com',       '1990-01-01', 'Male',   '+911234567890', '2024-01-01', 101, 3, 60000.00),
  (1002, 'Jane',    'Smith',    'jane.smith@example.com',     '1985-02-15', 'Female', '+911234567891', '2024-02-01', 102, 2, 65000.00),
  (1003, 'Alice',   'Johnson',  'alice.johnson@example.com',  '1992-03-20', 'Female', '+911234567892', '2024-03-01', 103, 1, 70000.00),
  (1004, 'Bob',     'Brown',    'bob.brown@example.com',      '1988-04-25', 'Male',   '+911234567893', '2024-04-01', 104, 4, 75000.00),
  (1005, 'Charlie', 'Davis',    'charlie.davis@example.com',  '1991-05-30', 'Male',   '+911234567894', '2024-05-01', 105, 5, 80000.00),
  (1006, 'Diana',   'Miller',   'diana.miller@example.com',   '1987-06-10', 'Female', '+911234567895', '2024-06-01', 106, 6, 85000.00),
  (1007, 'Eve',     'Wilson',   'eve.wilson@example.com',     '1993-07-15', 'Female', '+911234567896', '2024-07-01', 107, 7, 90000.00),
  (1008, 'Frank',   'Moore',    'frank.moore@example.com',    '1986-08-20', 'Male',   '+911234567897', '2024-08-01', 108, 8, 95000.00),
  (1009, 'Grace',   'Taylor',   'grace.taylor@example.com',   '1994-09-25', 'Female', '+911234567898', '2024-09-01', 109, 9, 100000.00),
  (1010, 'Henry',   'Anderson', 'henry.anderson@example.com', '1989-10-30', 'Male',   '+911234567899', '2024-10-01', 110, 10, 105000.00),
  (1011, 'Yash',    'Jain',     'yash@example.com',           '1990-06-12', 'Male',   '+919007008080', '2024-09-18', 109, 9, 750000.00);

INSERT INTO assigned_project (Emp_id, Job_id, Project_id, Manager_id) VALUES
  (1001, 101, 2001, 101),
  (1002, 102, 2002, 102),
  (1003, 103, 2003, 103),
  (1004, 104, 2004, 104),
  (1005, 105, 2005, 105),
  (1006, 106, 2006, 106),
  (1007, 107, 2007, 107),
  (1008, 108, 2008, 108),
  (1009, 109, 2009, 109),
  (1010, 110, 2010, 110),
  (1011, 109, 2011, 101);

INSERT INTO attendance (Emp_id, Date, Status) VALUES
  (1001, '2024-09-01', 'Present'),
  (1002, '2024-09-01', 'Absent'),
  (1003, '2024-09-01', 'Present'),
  (1004, '2024-09-01', 'Present'),
  (1005, '2024-09-01', 'Absent'),
  (1006, '2024-09-01', 'Present'),
  (1007, '2024-09-01', 'Present'),
  (1008, '2024-09-01', 'Absent'),
  (1009, '2024-09-01', 'Present'),
  (1010, '2024-09-01', 'Present'),
  (1001, '2024-09-12', 'Present'),
  (1005, '2024-09-13', 'Absent'),
  (1002, '2024-09-09', 'Personal Leave'),
  (1003, '2024-09-20', 'Absent'),
  (1011, '2024-09-02', 'Medical Leave'),
  (1011, '2024-09-03', 'Business Trip'),
  (1011, '2024-09-13', 'Present'),
  (1011, '2024-09-17', 'Absent'),
  (1011, '2024-09-21', 'Present'),
  (1011, '2024-09-25', 'Absent'),
  (1011, '2024-09-26', 'Present'),
  (1011, '2024-09-27', 'Personal Leave'),
  (1011, '2024-09-28', 'Personal Leave');

INSERT INTO userlogin (Username, Password, Login_type, Emp_id, Manager_id) VALUES
  ('rohitp',    '$2b$12$MhtAx48MnTa6RLhmEcpHhOV7N7y5udJz8bzq7lFH576XGzj.sI/wS', 1, NULL, NULL),
  ('hr1',       '$2b$12$zviEldCO3OnRPk.L/usaIOiq4jgIATq1AXnGanTyQOin5kLGtNEea', 1, NULL, NULL),
  ('mr1',       '$2b$12$2L6NKyQlVDQ38ivCTkmbw.jYXJ2NDp48j8TPaD0k8QLKy/zJ3UAJW', 2, NULL, 101),
  ('emp1',      '$2b$12$.u.YqHau4Mi9iET65LQ00.i1CQq0FxDLpRwhbwjbly48gNpUF3mxG', 3, 1011, NULL),
  ('jdoe',      '$2b$12$/nWPhCHoxQqUCNJlbJM0G.UydYtoi.pCAVs6nhk0fm56MX0jbSfk6', 1, NULL, NULL),
  ('asmith',    '$2b$12$rIzOWs38x6w0y9Q2aaTt8ucbPzgyeKf7hUBE5KfLOPDCc8pigPWmq', 2, NULL, 102),
  ('bwhite',    '$2b$12$ehiRRQ4kK/wakK.eeXCp5O6wzfIOgE/lFI3LyMZ3/B3TOBzuJJ0hy', 3, 1001, NULL),
  ('cjones',    '$2b$12$wcREM1IPHrFvyE9LCjGEu.LirttfD7izHqeeBkl7VKMR0D//124vS', 1, NULL, NULL),
  ('dgreen',    '$2b$12$r0H0fA4HHrHU.7cQ3zRkM.mp5GgUHYQBBjxX2JmkmNgKKwjLisKGa', 2, NULL, 104),
  ('ewilliams', '$2b$12$vZ3DXnDof7wekCQ1pmk5me69KxcpEXookBD8QPI6A4NZdzcP4Kvs2', 3, 1002, NULL);

SET FOREIGN_KEY_CHECKS = 1;
