<<<<<<< HEAD
/*we have to Admin table,user type table,website benefits*/
-- Use the VideoSummarizer database
USE VideoSummarizer;
-- Create the Users table
CREATE TABLE Users (
    user_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each user
    email NVARCHAR(150) NOT NULL UNIQUE,     -- User's email (must be unique)
    password_hash NVARCHAR(255) NOT NULL,    -- Hashed password (for security)
    reset_token NVARCHAR(255),               -- Token used for resetting password
    reset_token_expires DATETIME,            -- When the reset token expires
    created_at DATETIME DEFAULT GETDATE(),   -- Date and time when the user was created
    last_login DATETIME                      -- Date and time when the user last logged in
);
-- Create the Admins table
CREATE TABLE Admins (
    admin_id INT PRIMARY KEY IDENTITY(1,1),  -- Unique ID for each admin
    user_id INT UNIQUE,                      -- Links to the user in the Users table
    role NVARCHAR(50) NOT NULL,              -- Admin role (e.g., Super Admin)
    permissions NVARCHAR(MAX),               -- Admin permissions (can store as JSON text)
    created_at DATETIME DEFAULT GETDATE(),   -- Date and time when the admin was created
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE -- Links admin to user
);

-- Create the UserTypes table
CREATE TABLE UserTypes (
    user_type_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each user type
    user_type_name NVARCHAR(50) NOT NULL UNIQUE   -- User type name (Admin, Regular User, etc.)
);

-- Alter the Users table to add user_type_id
ALTER TABLE Users
ADD user_type_id INT,  -- Link to UserTypes table
    FOREIGN KEY (user_type_id) REFERENCES UserTypes(user_type_id); -- Creates a link between Users and UserTypes

-- Create the Videos table
CREATE TABLE Videos (
    video_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each video
    title NVARCHAR(255) NOT NULL,             -- Title of the video
    description NVARCHAR(MAX),                -- Video description
    url NVARCHAR(255) NOT NULL,               -- Video URL
    channel_name NVARCHAR(100),               -- YouTube channel name
    user_id INT,                              -- Links to the user who uploaded the video
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE -- Links video to user
);

-- Create the ProsCons table
CREATE TABLE ProsCons (
    pros_cons_id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),  -- Unique ID for pros and cons
    video_id INT,                                               -- Links to the video
    pros NVARCHAR(MAX),                                         -- Pros of the video
    cons NVARCHAR(MAX),                                         -- Cons of the video
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE -- Links pros/cons to video
);

-- Create the Summaries table
CREATE TABLE Summaries (
    summary_id INT PRIMARY KEY IDENTITY(1,1),     -- Unique ID for each summary
    video_id INT UNIQUE,                          -- Links to the video
    pros_cons_id UNIQUEIDENTIFIER,                -- Links to pros and cons
    summary_text NVARCHAR(MAX),                   -- Summary text
    created_at DATETIME DEFAULT GETDATE(),        -- Date and time when the summary was created
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE, -- Links summary to video
    FOREIGN KEY (pros_cons_id) REFERENCES ProsCons(pros_cons_id) -- Links summary to pros and cons
);

-- Create the FAQ table
CREATE TABLE FAQ (
    faq_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each FAQ
    question NVARCHAR(MAX),                 -- FAQ question
    answer NVARCHAR(MAX),                   -- FAQ answer
    created_at DATETIME DEFAULT GETDATE()   -- Date and time when the FAQ was created
);

-- Create the Feedback table
CREATE TABLE Feedback (
    feedback_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each feedback
    video_id INT,                                -- Links to the video
    user_id INT,                                 -- Links to the user who provided feedback
    feedback_text NVARCHAR(MAX),                 -- The actual feedback text
    created_at DATETIME DEFAULT GETDATE(),       -- Date and time when feedback was created
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE, -- Links feedback to video
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE NO ACTION  -- Links feedback to user
);

CREATE TABLE webBenefits(
    id INT IDENTITY(1,1) PRIMARY KEY,
    heading NVARCHAR(255),
    description NVARCHAR(MAX),
    image VARBINARY(MAX)
);


-- Stored procedure to add user feedback
CREATE PROCEDURE AddUserFeedback
    @user_id INT,
    @video_id INT,
    @feedback_text NVARCHAR(MAX)
AS
BEGIN
    -- Check if video exists
    IF NOT EXISTS (SELECT 1 FROM Videos WHERE video_id = @video_id)
    BEGIN
        PRINT 'Video not found.';
        RETURN;
    END

    -- Check if user exists
    IF NOT EXISTS (SELECT 1 FROM Users WHERE user_id = @user_id)
    BEGIN
        PRINT 'User not found.';
        RETURN;
    END

    -- Insert the feedback
    INSERT INTO Feedback (video_id, user_id, feedback_text, created_at)
    VALUES (@video_id, @user_id, @feedback_text, GETDATE());

    PRINT 'Feedback submitted successfully.';
END;

-- Stored procedure to reset user password
CREATE PROCEDURE ResetUserPassword
    @user_id INT,
    @new_password_hash NVARCHAR(255),
    @reset_token NVARCHAR(255)
AS
BEGIN
    DECLARE @current_time DATETIME = GETDATE()
    DECLARE @token NVARCHAR(255)
    DECLARE @token_expires DATETIME
    
    -- Get the token and its expiration date
    SELECT @token = reset_token, @token_expires = reset_token_expires
    FROM Users
    WHERE user_id = @user_id

    -- Check if the token is valid
    IF (@reset_token = @token AND @token_expires > @current_time)
    BEGIN
        -- Update the password
        UPDATE Users
        SET password_hash = @new_password_hash,
            reset_token = NULL, 
            reset_token_expires = NULL
        WHERE user_id = @user_id;

        PRINT 'Password updated successfully.';
    END
    ELSE
    BEGIN
        PRINT 'Invalid or expired reset token.';
    END
END;

-- Trigger to reset user password after update
CREATE TRIGGER UpdatePasswordOnReset
ON Users
AFTER UPDATE
AS
BEGIN
    DECLARE @user_id INT
    DECLARE @new_password NVARCHAR(255)
    DECLARE @reset_token NVARCHAR(255)
    DECLARE @current_time DATETIME = GETDATE()

    -- Check if the token is present and not expired
    SELECT @user_id = user_id, @reset_token = reset_token
    FROM inserted
    WHERE reset_token IS NOT NULL AND reset_token_expires > @current_time

    -- If user exists, call the reset password procedure
    IF @user_id IS NOT NULL
    BEGIN
        EXEC ResetUserPassword @user_id, @new_password, @reset_token;
    END
END;


-- Now, insert the required data:

-- Insert admin and regular users into UserTypes
INSERT INTO UserTypes (user_type_name)
VALUES ('Admin'), ('Regular User'), ('Moderator');

-- Insert an admin user (linked to Admin user type)
INSERT INTO Users (email, password_hash, user_type_id, created_at)
VALUES ('admin@example.com', 'hashedpassword123', (SELECT user_type_id FROM UserTypes WHERE user_type_name = 'Admin'), GETDATE());

-- Insert a regular user (linked to Regular User type)
INSERT INTO Users (email, password_hash, user_type_id, created_at)
VALUES ('user@example.com', 'userpassword123', (SELECT user_type_id FROM UserTypes WHERE user_type_name = 'Regular User'), GETDATE());

-- Insert FAQs into the FAQ table
INSERT INTO FAQ (question, answer, created_at)
VALUES
    ('What is Youtube Summary?', 'YouTube Summary is a service that provides a summarized version of YouTube videos, highlighting key points such as pros and cons.', GETDATE()),
    ('Can I save the transcripts of YouTube Summary?', 'Yes, you can save the transcripts of the YouTube Summary for future reference.', GETDATE()),
    ('Is YouTube Summary a free service?', 'Yes, YouTube Summary is a free service available to all users.', GETDATE()),
    ('How accurate are the summaries provided?', 'The summaries are generated using advanced AI algorithms, but accuracy may vary depending on the complexity of the video content.', GETDATE()),
    ('Do I need to create an account to use YouTube Summary?', 'Yes, creating an account is required to save transcripts and track your summary history.', GETDATE()),
    ('Can I request summaries for specific YouTube videos?', 'Yes, you can paste a YouTube link into the platform to generate a summary for any video.', GETDATE());


--Inserting Data into Web Benefits table
INSERT INTO webBenefits (heading, description, image)
SELECT
    'Try it now, it’s quick, easy, and convenient!' AS heading,
    'Cut through the noise and get to the point faster with our AI-powered YouTube Summary tool! If you’re tired of sifting through lengthy car reviews, this tool is perfect for you. It highlights the key pros and cons, giving you quick insights that save you time and hassle. Imagine watching less but knowing more—whether you’re a busy professional or a car enthusiast, this tool makes it easy to stay informed. With just a few clicks, you can make smarter decisions without the long video hours. Try it out and see how effortless staying updated can be!' AS description,
    BulkColumn AS image
FROM 
    OPENROWSET(BULK 'D:\\VideoSummarizer\\Prototype\\Frontend\\ClipWise\\src\\Components\\Images\\Hero Image.png', SINGLE_BLOB) AS img;

-- View the users and their types
SELECT u.user_id, u.email, ut.user_type_name
FROM Users u
JOIN UserTypes ut ON u.user_type_id = ut.user_type_id;

SELECT * FROM webBenefits;

=======
/*we have to Admin table,user type table,website benefits*/
-- Use the VideoSummarizer database
USE VideoSummarizer;
-- Create the Users table
CREATE TABLE Users (
    user_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each user
    email NVARCHAR(150) NOT NULL UNIQUE,     -- User's email (must be unique)
    password_hash NVARCHAR(255) NOT NULL,    -- Hashed password (for security)
    reset_token NVARCHAR(255),               -- Token used for resetting password
    reset_token_expires DATETIME,            -- When the reset token expires
    created_at DATETIME DEFAULT GETDATE(),   -- Date and time when the user was created
    last_login DATETIME                      -- Date and time when the user last logged in
);
-- Create the Admins table
CREATE TABLE Admins (
    admin_id INT PRIMARY KEY IDENTITY(1,1),  -- Unique ID for each admin
    user_id INT UNIQUE,                      -- Links to the user in the Users table
    role NVARCHAR(50) NOT NULL,              -- Admin role (e.g., Super Admin)
    permissions NVARCHAR(MAX),               -- Admin permissions (can store as JSON text)
    created_at DATETIME DEFAULT GETDATE(),   -- Date and time when the admin was created
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE -- Links admin to user
);

-- Create the UserTypes table
CREATE TABLE UserTypes (
    user_type_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each user type
    user_type_name NVARCHAR(50) NOT NULL UNIQUE   -- User type name (Admin, Regular User, etc.)
);

-- Alter the Users table to add user_type_id
ALTER TABLE Users
ADD user_type_id INT,  -- Link to UserTypes table
    FOREIGN KEY (user_type_id) REFERENCES UserTypes(user_type_id); -- Creates a link between Users and UserTypes

-- Create the Videos table
CREATE TABLE Videos (
    video_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each video
    title NVARCHAR(255) NOT NULL,             -- Title of the video
    description NVARCHAR(MAX),                -- Video description
    url NVARCHAR(255) NOT NULL,               -- Video URL
    channel_name NVARCHAR(100),               -- YouTube channel name
    user_id INT,                              -- Links to the user who uploaded the video
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE -- Links video to user
);

-- Create the ProsCons table
CREATE TABLE ProsCons (
    pros_cons_id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),  -- Unique ID for pros and cons
    video_id INT,                                               -- Links to the video
    pros NVARCHAR(MAX),                                         -- Pros of the video
    cons NVARCHAR(MAX),                                         -- Cons of the video
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE -- Links pros/cons to video
);

-- Create the Summaries table
CREATE TABLE Summaries (
    summary_id INT PRIMARY KEY IDENTITY(1,1),     -- Unique ID for each summary
    video_id INT UNIQUE,                          -- Links to the video
    pros_cons_id UNIQUEIDENTIFIER,                -- Links to pros and cons
    summary_text NVARCHAR(MAX),                   -- Summary text
    created_at DATETIME DEFAULT GETDATE(),        -- Date and time when the summary was created
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE, -- Links summary to video
    FOREIGN KEY (pros_cons_id) REFERENCES ProsCons(pros_cons_id) -- Links summary to pros and cons
);

-- Create the FAQ table
CREATE TABLE FAQ (
    faq_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each FAQ
    question NVARCHAR(MAX),                 -- FAQ question
    answer NVARCHAR(MAX),                   -- FAQ answer
    created_at DATETIME DEFAULT GETDATE()   -- Date and time when the FAQ was created
);

-- Create the Feedback table
CREATE TABLE Feedback (
    feedback_id INT PRIMARY KEY IDENTITY(1,1),   -- Unique ID for each feedback
    video_id INT,                                -- Links to the video
    user_id INT,                                 -- Links to the user who provided feedback
    feedback_text NVARCHAR(MAX),                 -- The actual feedback text
    created_at DATETIME DEFAULT GETDATE(),       -- Date and time when feedback was created
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE, -- Links feedback to video
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE NO ACTION  -- Links feedback to user
);

-- Stored procedure to add user feedback
CREATE PROCEDURE AddUserFeedback
    @user_id INT,
    @video_id INT,
    @feedback_text NVARCHAR(MAX)
AS
BEGIN
    -- Check if video exists
    IF NOT EXISTS (SELECT 1 FROM Videos WHERE video_id = @video_id)
    BEGIN
        PRINT 'Video not found.';
        RETURN;
    END

    -- Check if user exists
    IF NOT EXISTS (SELECT 1 FROM Users WHERE user_id = @user_id)
    BEGIN
        PRINT 'User not found.';
        RETURN;
    END

    -- Insert the feedback
    INSERT INTO Feedback (video_id, user_id, feedback_text, created_at)
    VALUES (@video_id, @user_id, @feedback_text, GETDATE());

    PRINT 'Feedback submitted successfully.';
END;

-- Stored procedure to reset user password
CREATE PROCEDURE ResetUserPassword
    @user_id INT,
    @new_password_hash NVARCHAR(255),
    @reset_token NVARCHAR(255)
AS
BEGIN
    DECLARE @current_time DATETIME = GETDATE()
    DECLARE @token NVARCHAR(255)
    DECLARE @token_expires DATETIME
    
    -- Get the token and its expiration date
    SELECT @token = reset_token, @token_expires = reset_token_expires
    FROM Users
    WHERE user_id = @user_id

    -- Check if the token is valid
    IF (@reset_token = @token AND @token_expires > @current_time)
    BEGIN
        -- Update the password
        UPDATE Users
        SET password_hash = @new_password_hash,
            reset_token = NULL, 
            reset_token_expires = NULL
        WHERE user_id = @user_id;

        PRINT 'Password updated successfully.';
    END
    ELSE
    BEGIN
        PRINT 'Invalid or expired reset token.';
    END
END;

-- Trigger to reset user password after update
CREATE TRIGGER UpdatePasswordOnReset
ON Users
AFTER UPDATE
AS
BEGIN
    DECLARE @user_id INT
    DECLARE @new_password NVARCHAR(255)
    DECLARE @reset_token NVARCHAR(255)
    DECLARE @current_time DATETIME = GETDATE()

    -- Check if the token is present and not expired
    SELECT @user_id = user_id, @reset_token = reset_token
    FROM inserted
    WHERE reset_token IS NOT NULL AND reset_token_expires > @current_time

    -- If user exists, call the reset password procedure
    IF @user_id IS NOT NULL
    BEGIN
        EXEC ResetUserPassword @user_id, @new_password, @reset_token;
    END
END;


-- Now, insert the required data:

-- Insert admin and regular users into UserTypes
INSERT INTO UserTypes (user_type_name)
VALUES ('Admin'), ('Regular User'), ('Moderator');

-- Insert an admin user (linked to Admin user type)
INSERT INTO Users (email, password_hash, user_type_id, created_at)
VALUES ('admin@example.com', 'hashedpassword123', (SELECT user_type_id FROM UserTypes WHERE user_type_name = 'Admin'), GETDATE());

-- Insert a regular user (linked to Regular User type)
INSERT INTO Users (email, password_hash, user_type_id, created_at)
VALUES ('user@example.com', 'userpassword123', (SELECT user_type_id FROM UserTypes WHERE user_type_name = 'Regular User'), GETDATE());

-- Insert FAQs into the FAQ table
INSERT INTO FAQ (question, answer, created_at)
VALUES
    ('What is Youtube Summary?', 'YouTube Summary is a service that provides a summarized version of YouTube videos, highlighting key points such as pros and cons.', GETDATE()),
    ('Can I save the transcripts of YouTube Summary?', 'Yes, you can save the transcripts of the YouTube Summary for future reference.', GETDATE()),
    ('Is YouTube Summary a free service?', 'Yes, YouTube Summary is a free service available to all users.', GETDATE()),
    ('How accurate are the summaries provided?', 'The summaries are generated using advanced AI algorithms, but accuracy may vary depending on the complexity of the video content.', GETDATE()),
    ('Do I need to create an account to use YouTube Summary?', 'Yes, creating an account is required to save transcripts and track your summary history.', GETDATE()),
    ('Can I request summaries for specific YouTube videos?', 'Yes, you can paste a YouTube link into the platform to generate a summary for any video.', GETDATE());

-- View the users and their types
SELECT u.user_id, u.email, ut.user_type_name
FROM Users u
JOIN UserTypes ut ON u.user_type_id = ut.user_type_id;
>>>>>>> 515d5ac36100181682a3cf7b34b2d94f80afdeb3
