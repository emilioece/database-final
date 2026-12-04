CREATE TABLE Users (
    user_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    date_of_birth DATE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE Lobby (
    lobby_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    room_code VARCHAR(8) NOT NULL UNIQUE,
    status VARCHAR(10) NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'playing', 'done')),
    current_round INT NOT NULL DEFAULT 0,
    host_user_id INT NOT NULL REFERENCES Users(user_id),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE LobbyUsers (
    lobby_id INT NOT NULL REFERENCES Lobby(lobby_id) ON DELETE CASCADE,
    user_id INT NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
    joined_at TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (lobby_id, user_id)
);

CREATE TABLE Topics (
    topic_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    topic_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE Questions (
    question_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    topic_id INT NOT NULL REFERENCES Topics(topic_id),
    question TEXT NOT NULL
);

CREATE TABLE Answers (
    answer_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id INT NOT NULL REFERENCES Questions(question_id) ON DELETE CASCADE,
    author_user_id INT NOT NULL REFERENCES Users(user_id),
    answer_text VARCHAR(255) NOT NULL,
    UNIQUE (question_id, author_user_id, answer_text)
);

CREATE TABLE LobbyQuestions (
    lobby_id INT NOT NULL REFERENCES Lobby(lobby_id) ON DELETE CASCADE,
    question_id INT NOT NULL REFERENCES Questions(question_id),
    round_number INT NOT NULL,
    target_user_id INT NOT NULL REFERENCES Users(user_id),
    PRIMARY KEY (lobby_id, round_number)
);

CREATE TABLE Guesses (
    guess_id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    lobby_id INT NOT NULL REFERENCES Lobby(lobby_id) ON DELETE CASCADE,
    user_id INT NOT NULL REFERENCES Users(user_id),
    question_id INT NOT NULL REFERENCES Questions(question_id),
    round_number INT NOT NULL,
    guess_text VARCHAR(255) NOT NULL,
    score NUMERIC,
    guessed_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE (lobby_id, round_number, user_id),
    FOREIGN KEY (lobby_id, round_number)
        REFERENCES LobbyQuestions (lobby_id, round_number) ON DELETE CASCADE,
    CHECK (score IS NULL OR (score >= 0 AND score <= 100))
);
