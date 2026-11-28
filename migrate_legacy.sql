-- Run once on a backup-tested legacy ExpenseTracker database.
-- Original descriptions remain available. Existing rows start as Uncategorized.
-- MySQL rounds FLOAT amounts to two decimal places during conversion.
ALTER TABLE ExpenseTracker
    ADD COLUMN Category VARCHAR(80) NOT NULL DEFAULT 'Uncategorized' AFTER Description,
    MODIFY COLUMN Amount DECIMAL(12,2) NULL;
