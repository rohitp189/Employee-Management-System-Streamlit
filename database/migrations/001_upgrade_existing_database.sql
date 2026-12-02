-- Upgrades a database created from the original Database.sql dump so it works
-- with the current version of the app. Existing data is kept.
--
--   mysql -u root -p EmployeeDBMS < database/migrations/001_upgrade_existing_database.sql
--
-- Plain-text passwords keep working: each one is replaced with a bcrypt hash
-- the first time its owner signs in.

-- Remove duplicate attendance rows so (Emp_id, Date) can become the primary key.
CREATE TABLE attendance_dedup AS SELECT DISTINCT Emp_id, Date, Status FROM attendance;
DELETE FROM attendance;
INSERT IGNORE INTO attendance (Emp_id, Date, Status) SELECT Emp_id, Date, Status FROM attendance_dedup;
DROP TABLE attendance_dedup;
ALTER TABLE attendance ADD PRIMARY KEY (Emp_id, Date);

-- One assignment per employee and project.
CREATE TABLE assigned_dedup AS
  SELECT Emp_id, Project_id, MIN(Job_id) AS Job_id, MIN(Manager_id) AS Manager_id
  FROM assigned_project GROUP BY Emp_id, Project_id;
DELETE FROM assigned_project;
INSERT INTO assigned_project (Emp_id, Job_id, Project_id, Manager_id)
  SELECT Emp_id, Job_id, Project_id, Manager_id FROM assigned_dedup;
DROP TABLE assigned_dedup;
ALTER TABLE assigned_project ADD PRIMARY KEY (Emp_id, Project_id);

-- Larger money columns.
ALTER TABLE project MODIFY Budget DECIMAL(12, 2) NOT NULL;
ALTER TABLE employee MODIFY Salary DECIMAL(10, 2) NOT NULL;

-- Link login accounts to the employee or manager they belong to.
ALTER TABLE userlogin
  ADD COLUMN Emp_id INT NULL AFTER Login_type,
  ADD COLUMN Manager_id INT NULL AFTER Emp_id,
  ADD UNIQUE KEY uq_userlogin_username (Username);

-- Link the demo accounts. HR can link any other account from the "User accounts" page.
UPDATE userlogin SET Emp_id = 1011 WHERE Username = 'emp1';
UPDATE userlogin SET Emp_id = 1001 WHERE Username = 'bwhite';
UPDATE userlogin SET Emp_id = 1002 WHERE Username = 'ewilliams';
UPDATE userlogin SET Manager_id = 101 WHERE Username = 'mr1';
UPDATE userlogin SET Manager_id = 102 WHERE Username = 'asmith';
UPDATE userlogin SET Manager_id = 104 WHERE Username = 'dgreen';
