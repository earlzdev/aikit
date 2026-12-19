# Bonus time · A parent rewards a child for finishing a task

## J-1 Earn minutes
Given: A child has five minutes and an open task
When: The child finishes it and a parent approves
Then: The child sees twenty minutes
Then: The parent sees Approved
Rules: BT-3
Diagram: bonus.c4

## J-2 Repeat approval
Given: Two parents have opened the same pending request
When: One approves and the other approves from the stale screen
Then: Both parents see Approved
Then: The child still has twenty minutes
Walk: Start with five minutes. Check the balance after the first approval. Retry on the second device, refresh both parents and reopen the balance.
Rules: BT-3, BT-4
Diagram: bonus.c4
