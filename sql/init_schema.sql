CREATE TABLE IF NOT EXISTS conversations
(
    customer_id UUID,
    conversation_id UUID,
    agent_id UUID,
    call_start DateTime,
    call_end DateTime,
    call_duration_sec Int32,
    call_status Enum8(
        'Answered' = 1,
        'Missed' = 2,
        'Rejected' = 3,
        'Hangup' = 4,
        'Voicemail' = 5
    ),
    transcript String,
    sentiment_score Float64,
    keywords Array(String),
    created_at DateTime DEFAULT now(),
    updated_at DateTime DEFAULT now()
)
ENGINE = MergeTree()
ORDER BY (customer_id, agent_id, call_start);
