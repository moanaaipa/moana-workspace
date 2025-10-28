CREATE OR REPLACE PROCEDURE create_user_usages(user_id_param TEXT)
LANGUAGE plpgsql
AS $$
BEGIN
    -- First deactivate all existing usages for the user
    UPDATE usages
    SET
        is_active = false,
        updated_at = CURRENT_TIMESTAMP
    WHERE user_id = user_id_param;

    -- Data analyst agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RkPPVrJBUv7GDJ',
        jsonb_build_object(
            'agent_type', 'oleg',
            'chat_messages_limit', 10,
            'chat_messages_sent', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- Kaspi agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RkPOG5pvkLpwlP',
        jsonb_build_object(
            'agent_type', 'elvira',
            'chat_messages_limit', 10,
            'chat_messages_sent', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- Calls agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RkMfwYh1ASi9Qt',
        jsonb_build_object(
            'agent_type', 'calls',
            'media_upload_limit', 10,
            'media_uploaded', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- Recruiter agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RjEoHzC83FM9pL',
        jsonb_build_object(
            'agent_type', 'recruiter',
            'candidates_upload_limit', 10,
            'candidates_uploaded', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- HR agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_Rfu3X5mUyJgNM6',
        jsonb_build_object(
            'agent_type', 'hr',
            'chat_messages_limit', 10,
            'chat_messages_sent', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- Librarian agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RdhR8O1o6Ajvik',
        jsonb_build_object(
            'agent_type', 'librarian',
            'input_files_pages_limit', 10,
            'question_files_pages_limit', 10,
            'input_files_pages_uploaded', 0,
            'question_files_pages_uploaded', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- Lecture agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_Rcu2gSMozh0rXz',
        jsonb_build_object(
            'agent_type', 'lecture',
            'lecture_video_limit', 10,
            'videos_created', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    -- YouTube agent
    INSERT INTO usages (id, user_id, stripe_product_id, details, is_active, created_at, updated_at)
    VALUES (
        gen_random_uuid()::TEXT,
        user_id_param,
        'prod_RaJh44riysI4Lb',
        jsonb_build_object(
            'agent_type', 'youtube',
            'youtube_video_limit', 10,
            'videos_created', 0,
            'is_trial', true,
            'trial_end', (CURRENT_TIMESTAMP + INTERVAL '3 days')::TEXT,
            'trial_status', 'active'
        ),
        true,
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );

    COMMIT;
END;
$$;