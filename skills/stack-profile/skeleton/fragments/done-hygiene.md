11. No untracked `TODO` (every TODO cites a task id), no commented-out code, no debug output, no secrets. New configuration is in `.env.example` with a placeholder.
12. Access control: every new endpoint, table or bucket has its authorization rule and a test that a stranger is refused. Access is never widened to make a test pass.
