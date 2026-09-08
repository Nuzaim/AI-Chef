-- Idempotent schema required by ChainlitDataLayer (Chainlit 2.11.1).
CREATE TABLE IF NOT EXISTS "User" (id TEXT PRIMARY KEY, identifier TEXT UNIQUE NOT NULL, metadata JSONB, "createdAt" TIMESTAMPTZ, "updatedAt" TIMESTAMPTZ);
CREATE TABLE IF NOT EXISTS "Thread" (id TEXT PRIMARY KEY, "createdAt" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP, "updatedAt" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP, "deletedAt" TIMESTAMPTZ, name TEXT, "userId" TEXT, "userIdentifier" TEXT, tags TEXT[], metadata JSONB);
CREATE TABLE IF NOT EXISTS "Step" (id TEXT PRIMARY KEY, name TEXT, type TEXT, "threadId" TEXT, "parentId" TEXT, streaming BOOLEAN, "waitForAnswer" BOOLEAN, "showInput" TEXT, "isError" BOOLEAN, input TEXT, output TEXT, metadata JSONB, "createdAt" TIMESTAMPTZ, "startTime" TIMESTAMPTZ, "endTime" TIMESTAMPTZ, generation JSONB);
CREATE TABLE IF NOT EXISTS "Element" (id TEXT PRIMARY KEY, "threadId" TEXT, "stepId" TEXT, type TEXT, url TEXT, "chainlitKey" TEXT, name TEXT, display TEXT, "objectKey" TEXT, size TEXT, page INTEGER, props JSONB, metadata JSONB, language TEXT, mime TEXT, content TEXT);
CREATE TABLE IF NOT EXISTS "Feedback" (id TEXT PRIMARY KEY, "stepId" TEXT, "threadId" TEXT, name TEXT, value DOUBLE PRECISION, comment TEXT);

-- Upgrade databases initialized by earlier versions of this project.
ALTER TABLE "Thread" ADD COLUMN IF NOT EXISTS "updatedAt" TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE "Thread" ADD COLUMN IF NOT EXISTS "deletedAt" TIMESTAMPTZ;
ALTER TABLE "Thread" ALTER COLUMN "createdAt" SET DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE "Step" ADD COLUMN IF NOT EXISTS "isError" BOOLEAN;
ALTER TABLE "Feedback" ADD COLUMN IF NOT EXISTS "stepId" TEXT;

DO $$
BEGIN
    -- PostgreSQL folds the old, unquoted isError column to lowercase.
    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'Step'
          AND column_name = 'iserror'
    ) THEN
        EXECUTE 'UPDATE "Step" SET "isError" = iserror WHERE "isError" IS NULL';
    END IF;

    IF EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name = 'Feedback'
          AND column_name = 'forId'
    ) THEN
        EXECUTE 'UPDATE "Feedback" SET "stepId" = "forId" WHERE "stepId" IS NULL';
    END IF;
END $$;
