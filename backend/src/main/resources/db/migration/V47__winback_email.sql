ALTER TABLE user_accounts
    ADD COLUMN IF NOT EXISTS marketing_opt_out_at TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS last_winback_email_at TIMESTAMPTZ NULL;