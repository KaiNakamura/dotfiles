---
name: pr-iteration
description: Update a PR after review feedback. The description shows only the current state; each round goes in a comment. Use whenever you push changes to an open PR, especially visual ones.
---

A PR description is what the reviewer approves. It shows only the current state of the branch. The history of how it got there goes in comments.

## The description

- Rewrite it from scratch on every update. Don't append to it.
- Describe the branch as it is now. No "Latest:", "Update:", "Round 2", "previously", or "now X instead of Y".
- Recapture every screenshot and GIF from the current code. Delete the old ones from wherever the media is hosted, so no stale image can be linked.
  - A "before" image is fine if it is captioned "Before (base branch)".
- List only questions that are still open.

## The comment

For each round, post one comment:

- Quote the feedback the round answers, in the reviewer's own words.
- One bullet per change, plus anything you pushed back on and why.
- The new images for this round, at their own permanent links so they don't change later.
  - For example, link them at the media commit's SHA.
- Short. The description has the detail.

The comments are the history of the PR: someone scrolling down sees how the design changed and why. The description at the top stays the one thing to approve.

## Order

1. Push the code.
2. Upload the new media and remove the old media.
3. Rewrite the description.
4. Post the comment.
5. Give the user the PR link.

Don't post images in chat unless the user is choosing between concepts. Otherwise they belong on the PR.
