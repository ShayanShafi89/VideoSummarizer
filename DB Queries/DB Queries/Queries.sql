/*we have to Admin table,user type table,website benefits*/


CREATE TABLE Users (
    user_id INT PRIMARY KEY IDENTITY(1,1),
    email NVARCHAR(150) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    reset_token NVARCHAR(255),
    reset_token_expires DATETIME, 
    created_at DATETIME DEFAULT GETDATE(),
    last_login DATETIME
);

CREATE TABLE Videos (
    video_id INT PRIMARY KEY IDENTITY(1,1),
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    url NVARCHAR(255) NOT NULL,
    channel_name NVARCHAR(100),
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE 
);

CREATE TABLE ProsCons (
    pros_cons_id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    video_id INT,
    pros NVARCHAR(MAX),
    cons NVARCHAR(MAX),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE
);

CREATE TABLE Summaries (
    summary_id INT PRIMARY KEY IDENTITY(1,1),
    video_id INT UNIQUE,
    pros_cons_id UNIQUEIDENTIFIER,
    summary_text NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE,
    FOREIGN KEY (pros_cons_id) REFERENCES ProsCons(pros_cons_id)
);

CREATE TABLE FAQ (
    faq_id INT PRIMARY KEY IDENTITY(1,1),
    question NVARCHAR(MAX),
    answer NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE()
);

INSERT INTO FAQ (question, answer, created_at)
VALUES
    ('What is Youtube Summary?', 'YouTube Summary is a service that provides a summarized version of YouTube videos, highlighting key points such as pros and cons.', GETDATE()),
    ('Can I save the transcripts of YouTube Summary?', 'Yes, you can save the transcripts of the YouTube Summary for future reference.', GETDATE()),
    ('Is YouTube Summary a free service?', 'Yes, YouTube Summary is a free service available to all users.', GETDATE()),
    ('How accurate are the summaries provided?', 'The summaries are generated using advanced AI algorithms, but accuracy may vary depending on the complexity of the video content.', GETDATE()),
    ('Do I need to create an account to use YouTube Summary?', 'Yes, creating an account is required to save transcripts and track your summary history.', GETDATE()),
    ('Can I request summaries for specific YouTube videos?', 'Yes, you can paste a YouTube link into the platform to generate a summary for any video.', GETDATE());


CREATE TABLE Feedback (
    feedback_id INT PRIMARY KEY IDENTITY(1,1),
    video_id INT,
    user_id INT,
    feedback_text NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE NO ACTION
);

CREATE PROCEDURE AddUserFeedback
    @user_id INT,
    @video_id INT,
    @feedback_text NVARCHAR(MAX)
AS
BEGIN
    IF NOT EXISTS (SELECT 1 FROM Videos WHERE video_id = @video_id)
    BEGIN
        PRINT 'Video not found.';
        RETURN;
    END

    IF NOT EXISTS (SELECT 1 FROM Users WHERE user_id = @user_id)
    BEGIN
        PRINT 'User not found.';
        RETURN;
    END

    INSERT INTO Feedback (video_id, user_id, feedback_text, created_at)
    VALUES (@video_id, @user_id, @feedback_text, GETDATE());

    PRINT 'Feedback submitted successfully.';
END;


CREATE PROCEDURE ResetUserPassword
    @user_id INT,
    @new_password_hash NVARCHAR(255),
    @reset_token NVARCHAR(255)
AS
BEGIN
    DECLARE @current_time DATETIME = GETDATE()
    DECLARE @token NVARCHAR(255)
    DECLARE @token_expires DATETIME
    
    SELECT @token = reset_token, @token_expires = reset_token_expires
    FROM Users
    WHERE user_id = @user_id

    IF (@reset_token = @token AND @token_expires > @current_time)
    BEGIN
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


CREATE TRIGGER UpdatePasswordOnReset
ON Users
AFTER UPDATE
AS
BEGIN
    DECLARE @user_id INT
    DECLARE @new_password NVARCHAR(255)
    DECLARE @reset_token NVARCHAR(255)
    DECLARE @current_time DATETIME = GETDATE()

    SELECT @user_id = user_id, @reset_token = reset_token
    FROM inserted
    WHERE reset_token IS NOT NULL AND reset_token_expires > @current_time

    IF @user_id IS NOT NULL
    BEGIN
        EXEC ResetUserPassword @user_id, @new_password, @reset_token;
    END
END;

