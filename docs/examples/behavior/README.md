# Product journeys

## [Bonus time · A parent rewards a child for finishing a task](capabilities/bonus-time/spec.md)

| Journey | Given | When | Then | Rules | Last walk |
|---|---|---|---|---|---|
| [J-1 Earn minutes](bonus.c4) | A child has five minutes and an open task | The child finishes it and a parent approves | The child sees twenty minutes / The parent sees Approved | BT-3 | Not run |
| [J-2 Repeat approval](bonus.c4) | Two parents have opened the same pending request | One approves and the other approves from the stale screen | Both parents see Approved / The child still has twenty minutes | BT-3, BT-4 | Not run |

## [Tasks · A child sends work to a parent](capabilities/tasks/spec.md)

| Journey | Given | When | Then | Rules | Last walk |
|---|---|---|---|---|---|
| J-3 Finish offline | A child is offline | The child marks a task done and reconnects | A parent sees one pending request / The child's balance stays unchanged until approval | BT-5 | Not run |
