# Check the build against the mockup

Read when comparing a build to the picked mockup.

- Put a screenshot of the real build beside the mockup, at the same size and state, and list every difference.
- **Check the frame before calling a difference a gap.** Common capture mistakes:
  - an older build, not the one the pick applies to (take the revision from the build's own record);
  - the first frame of an opening dialog or page instead of the settled one;
  - mid-transition captures (a half-faded dialog looks transparent);
  - a test setup that cannot show the pick (a grouped list needs items outside the group; a table style needs enough
    rows to scroll).
- Re-capture, then list what really differs. Fix those, or ask whether the difference is acceptable.
