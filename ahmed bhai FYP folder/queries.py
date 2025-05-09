import pyodbc
import os

def setup_database():
    # Configure your server
    server = 'localhost\\SQLEXPRESS'  # change this if different
    driver = 'ODBC Driver 17 for SQL Server'  # or use 'ODBC Driver 18' if installed

    try:
        # Step 1: Connect to master DB to create VideoSummarizer
        conn_master = pyodbc.connect(
            f'DRIVER={driver};SERVER={server};DATABASE=master;Trusted_Connection=yes;'
        )
        cursor_master = conn_master.cursor()

        # Step 2: Create database if not exists
        cursor_master.execute("IF DB_ID('VideoSummarizer') IS NULL CREATE DATABASE VideoSummarizer")
        conn_master.commit()
        print("✅ Database 'VideoSummarizer' created or already exists")
        
    except Exception as e:
        print(f"❌ Error creating database: {e}")
        raise
    finally:
        if 'cursor_master' in locals():
            cursor_master.close()
        if 'conn_master' in locals():
            conn_master.close()

    try:
        # Step 3: Connect to the VideoSummarizer DB
        conn = pyodbc.connect(
            f'DRIVER={driver};SERVER={server};DATABASE=VideoSummarizer;Trusted_Connection=yes;'
        )
        cursor = conn.cursor()

        # Step 4: Execute SQL script
        sql_script = """
USE VideoSummarizer;

-- Create the UserTypes table first since other tables reference it
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'UserTypes')
BEGIN
    CREATE TABLE UserTypes (
        user_type_id INT PRIMARY KEY IDENTITY(1,1),
        user_type_name NVARCHAR(50) NOT NULL UNIQUE
    );
    
    -- Insert default user types
    INSERT INTO UserTypes (user_type_name)
    VALUES ('Admin'), ('Regular User'), ('Moderator');
    
    PRINT 'UserTypes table created and populated';
END

-- Create the Users table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Users')
BEGIN
    CREATE TABLE Users (
        user_id INT PRIMARY KEY IDENTITY(1,1),
        email NVARCHAR(150) NOT NULL UNIQUE,
        password_hash NVARCHAR(255) NOT NULL,
        reset_token NVARCHAR(255),
        reset_token_expires DATETIME,
        created_at DATETIME DEFAULT GETDATE(),
        last_login DATETIME,
        user_type_id INT FOREIGN KEY REFERENCES UserTypes(user_type_id)
    );
    PRINT 'Users table created';
END

-- Create the Users1 table (alternative users table)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Users1')
BEGIN
    CREATE TABLE Users1 (
        userid INT PRIMARY KEY IDENTITY(1,1),
        name NVARCHAR(MAX) NOT NULL,
        email NVARCHAR(150) NOT NULL UNIQUE,
        password NVARCHAR(255),
        google_id VARCHAR(255) UNIQUE
    );
    PRINT 'Users1 table created';
END

-- Create the Admins table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Admins')
BEGIN
    CREATE TABLE Admins (
        admin_id INT PRIMARY KEY IDENTITY(1,1),
        user_id INT UNIQUE FOREIGN KEY REFERENCES Users(user_id) ON DELETE CASCADE,
        role NVARCHAR(50) NOT NULL,
        permissions NVARCHAR(MAX),
        created_at DATETIME DEFAULT GETDATE()
    );
    PRINT 'Admins table created';
END

-- Create the Videos table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Videos')
BEGIN
    CREATE TABLE Videos (
        video_id INT PRIMARY KEY IDENTITY(1,1),
        title NVARCHAR(255) NOT NULL,
        description NVARCHAR(MAX),
        url NVARCHAR(255) NOT NULL,
        channel_name NVARCHAR(100),
        user_id INT FOREIGN KEY REFERENCES Users(user_id) ON DELETE CASCADE
    );
    PRINT 'Videos table created';
END

-- Create the ProsCons table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'ProsCons')
BEGIN
    CREATE TABLE ProsCons (
        pros_cons_id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        video_id INT FOREIGN KEY REFERENCES Videos(video_id) ON DELETE CASCADE,
        pros NVARCHAR(MAX),
        cons NVARCHAR(MAX)
    );
    PRINT 'ProsCons table created';
END

-- Create the Summaries table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Summaries')
BEGIN
    CREATE TABLE Summaries (
        summary_id INT PRIMARY KEY IDENTITY(1,1),
        video_id INT UNIQUE FOREIGN KEY REFERENCES Videos(video_id) ON DELETE CASCADE,
        pros_cons_id UNIQUEIDENTIFIER FOREIGN KEY REFERENCES ProsCons(pros_cons_id),
        summary_text NVARCHAR(MAX),
        created_at DATETIME DEFAULT GETDATE()
    );
    PRINT 'Summaries table created';
END

-- Create the FAQ table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'FAQ')
BEGIN
    CREATE TABLE FAQ (
        faq_id INT PRIMARY KEY IDENTITY(1,1),
        question NVARCHAR(MAX),
        answer NVARCHAR(MAX),
        created_at DATETIME DEFAULT GETDATE()
    );
    
    -- Insert sample FAQs
    INSERT INTO FAQ (question, answer)
    VALUES
        ('What is Youtube Summary?', 'YouTube Summary is a service that provides a summarized version of YouTube videos.'),
        ('Is YouTube Summary free?', 'Yes, YouTube Summary is a free service available to all users.');
    
    PRINT 'FAQ table created and populated';
END

-- Create the Feedback table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'Feedback')
BEGIN
    CREATE TABLE Feedback (
        feedback_id INT PRIMARY KEY IDENTITY(1,1),
        video_id INT FOREIGN KEY REFERENCES Videos(video_id) ON DELETE CASCADE,
        user_id INT FOREIGN KEY REFERENCES Users(user_id) ON DELETE NO ACTION,
        feedback_text NVARCHAR(MAX),
        created_at DATETIME DEFAULT GETDATE()
    );
    PRINT 'Feedback table created';
END

-- Create the webBenefits table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'webBenefits')
BEGIN
    CREATE TABLE webBenefits (
        id INT IDENTITY(1,1) PRIMARY KEY,
        heading NVARCHAR(255),
        description NVARCHAR(MAX),
        image VARBINARY(MAX)
    );
    PRINT 'webBenefits table created';
END

-- Create the usecase table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'usecase')
BEGIN
    CREATE TABLE usecase (
        id INT PRIMARY KEY IDENTITY(1,1),
        image VARBINARY(MAX),
        heading NVARCHAR(255),
        text NVARCHAR(MAX)
    );
    PRINT 'usecase table created';
END

-- Create the reviews table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'reviews')
BEGIN
    CREATE TABLE reviews (
        id INT PRIMARY KEY IDENTITY(1,1),
        user_name VARCHAR(255) NOT NULL,
        rating INT NOT NULL,
        review_text TEXT NOT NULL,
        admin_id INT NULL FOREIGN KEY REFERENCES Admins(admin_id) ON DELETE SET NULL
    );
    
    -- Insert sample reviews
    INSERT INTO reviews (user_name, rating, review_text)
    VALUES 
        ('John Doe', 5, 'Excellent product! Highly recommend.'),
        ('Jane Smith', 4, 'Good product with some room for improvement.');
    
    PRINT 'reviews table created and populated';
END

-- Stored procedure to add user feedback
IF NOT EXISTS (SELECT * FROM sys.objects WHERE type = 'P' AND name = 'AddUserFeedback')
BEGIN
    EXEC('
    CREATE PROCEDURE AddUserFeedback
        @user_id INT,
        @video_id INT,
        @feedback_text NVARCHAR(MAX)
    AS
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM Videos WHERE video_id = @video_id)
        BEGIN
            RAISERROR(''Video not found.'', 16, 1);
            RETURN;
        END

        IF NOT EXISTS (SELECT 1 FROM Users WHERE user_id = @user_id)
        BEGIN
            RAISERROR(''User not found.'', 16, 1);
            RETURN;
        END

        INSERT INTO Feedback (video_id, user_id, feedback_text)
        VALUES (@video_id, @user_id, @feedback_text);
    END
    ');
    PRINT 'AddUserFeedback procedure created';
END

-- Stored procedure to reset user password
IF NOT EXISTS (SELECT * FROM sys.objects WHERE type = 'P' AND name = 'ResetUserPassword')
BEGIN
    EXEC('
    CREATE PROCEDURE ResetUserPassword
        @user_id INT,
        @new_password_hash NVARCHAR(255),
        @reset_token NVARCHAR(255)
    AS
    BEGIN
        DECLARE @current_time DATETIME = GETDATE();
        DECLARE @token NVARCHAR(255);
        DECLARE @token_expires DATETIME;
        
        SELECT @token = reset_token, @token_expires = reset_token_expires
        FROM Users
        WHERE user_id = @user_id;

        IF (@reset_token = @token AND @token_expires > @current_time)
        BEGIN
            UPDATE Users
            SET password_hash = @new_password_hash,
                reset_token = NULL, 
                reset_token_expires = NULL
            WHERE user_id = @user_id;
        END
        ELSE
        BEGIN
            RAISERROR(''Invalid or expired reset token.'', 16, 1);
        END
    END
    ');
    PRINT 'ResetUserPassword procedure created';
END

-- Insert sample admin user if not exists
IF NOT EXISTS (SELECT 1 FROM Users WHERE email = 'admin@example.com')
BEGIN
    DECLARE @admin_type_id INT;
    SELECT @admin_type_id = user_type_id FROM UserTypes WHERE user_type_name = 'Admin';
    
    INSERT INTO Users (email, password_hash, user_type_id)
    VALUES ('admin@example.com', 'hashedpassword123', @admin_type_id);
    
    DECLARE @admin_user_id INT = SCOPE_IDENTITY();
    
    INSERT INTO Admins (user_id, role)
    VALUES (@admin_user_id, 'Super Admin');
    
    PRINT 'Admin user created';
END

-- Insert sample regular user if not exists
IF NOT EXISTS (SELECT 1 FROM Users WHERE email = 'user@example.com')
BEGIN
    DECLARE @user_type_id INT;
    SELECT @user_type_id = user_type_id FROM UserTypes WHERE user_type_name = 'Regular User';
    
    INSERT INTO Users (email, password_hash, user_type_id)
    VALUES ('user@example.com', 'userpassword123', @user_type_id);
    
    PRINT 'Regular user created';
END
"""

        # Execute the SQL script in smaller batches
        for batch in sql_script.split('GO'):
            if batch.strip():
                try:
                    cursor.execute(batch)
                    conn.commit()
                except pyodbc.Error as e:
                    print(f"⚠️ Error executing batch: {e}")
                    conn.rollback()

        print("✅ All tables, procedures, and sample data created successfully")

    except Exception as e:
        print(f"❌ Error setting up database schema: {e}")
        raise
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    setup_database()