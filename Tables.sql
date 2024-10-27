-- Users Table: Added fields for better relationship and enhanced security
CREATE TABLE Users (
    user_id INT PRIMARY KEY IDENTITY(1,1),
    email NVARCHAR(150) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    reset_token NVARCHAR(255), -- Token for password reset
    reset_token_expires DATETIME, -- Expiration of reset token
    created_at DATETIME DEFAULT GETDATE(),
    last_login DATETIME
);

-- Videos Table: Added relationship to Users and changed structure
CREATE TABLE Videos (
    video_id INT PRIMARY KEY IDENTITY(1,1),
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX),
    url NVARCHAR(255) NOT NULL,
    channel_name NVARCHAR(100),
    user_id INT,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE -- Video owner
);

-- Pros and Cons Table: Separate table for pros and cons with UUID as key
CREATE TABLE ProsCons (
    pros_cons_id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    video_id INT,
    pros NVARCHAR(MAX),
    cons NVARCHAR(MAX),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE
);

-- Summaries Table: Reference to ProsCons table instead of storing pros/cons directly
CREATE TABLE Summaries (
    summary_id INT PRIMARY KEY IDENTITY(1,1),
    video_id INT UNIQUE,
    pros_cons_id UNIQUEIDENTIFIER,
    summary_text NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE,
    FOREIGN KEY (pros_cons_id) REFERENCES ProsCons(pros_cons_id)
);

-- FAQ Table: Contains frequently asked questions and answers
CREATE TABLE FAQ (
    faq_id INT PRIMARY KEY IDENTITY(1,1),
    question NVARCHAR(MAX),
    answer NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE()
);

-- Feedback Table: User feedback for the videos
CREATE TABLE Feedback (
    feedback_id INT PRIMARY KEY IDENTITY(1,1),
    video_id INT,
    user_id INT,
    feedback_text NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (video_id) REFERENCES Videos(video_id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- Trigger for password reset: Automatically updates password when the reset token is valid
CREATE TRIGGER UpdatePasswordOnReset
ON Users
AFTER UPDATE
AS
BEGIN
    IF UPDATE(reset_token) -- When reset_token is updated
    BEGIN
        DECLARE @user_id INT
        DECLARE @current_time DATETIME = GETDATE()

        -- Check if reset_token and its expiration date are valid
        SELECT @user_id = user_id
        FROM inserted
        WHERE reset_token IS NOT NULL AND reset_token_expires > @current_time

        IF @user_id IS NOT NULL
        BEGIN
            -- Logic to update the password would be implemented here, possibly calling a stored procedure
            -- Example: UPDATE Users SET password_hash = 'new_password_hash' WHERE user_id = @user_id;
        END
    END
END;
