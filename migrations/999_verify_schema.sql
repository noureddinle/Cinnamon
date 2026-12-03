-- Optional verification script. Run after all migrations.

DO $$
DECLARE
    expected_tables TEXT[] := ARRAY[
        'users',
        'user_sessions',
        'workspaces',
        'workspace_members',
        'workspace_invitations',
        'integrations',
        'meetings',
        'speakers',
        'meeting_participants',
        'meeting_assets',
        'transcript_versions',
        'transcript_segments',
        'ai_runs',
        'meeting_analyses',
        'notes',
        'note_versions',
        'decisions',
        'action_items',
        'topics',
        'meeting_topics',
        'meeting_vector_chunks',
        'ai_job_executions',
        'ai_chat_threads',
        'ai_chat_messages',
        'ai_chat_sources',
        'calendar_events',
        'subscriptions',
        'usage_events',
        'audit_logs',
        'webhook_endpoints',
        'webhook_deliveries',
        'api_keys',
        'proposals'
    ];
    missing_table TEXT;
BEGIN
    FOREACH missing_table IN ARRAY expected_tables
    LOOP
        IF to_regclass('public.' || missing_table) IS NULL THEN
            RAISE EXCEPTION 'Missing expected table: %', missing_table;
        END IF;
    END LOOP;
END
$$;

SELECT
    extname,
    extversion
FROM pg_extension
WHERE extname IN ('pgcrypto', 'citext', 'vector')
ORDER BY extname;

SELECT
    COUNT(*) AS migration_table_count
FROM information_schema.tables
WHERE table_schema = 'public'
  AND table_name = ANY(ARRAY[
      'users','user_sessions','workspaces','workspace_members',
      'workspace_invitations','integrations','meetings','speakers',
      'meeting_participants','meeting_assets','transcript_versions',
      'transcript_segments','ai_runs','meeting_analyses','notes',
      'note_versions','decisions','action_items','topics','meeting_topics',
      'meeting_vector_chunks','ai_job_executions','ai_chat_threads',
      'ai_chat_messages','ai_chat_sources','calendar_events',
      'subscriptions','usage_events','audit_logs','webhook_endpoints',
      'webhook_deliveries','api_keys','proposals'
  ]);
