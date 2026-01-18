---
description: How to push changes to Git
---

To push your changes to GitHub, follow these steps in your terminal:

1. **Stage your changes:**
   ```powershell
   git add .
   ```

2. **Commit your changes:**
   ```powershell
   git commit -m "Add support for adding channels/groups by ID and remove forwarding support"
   ```

3. **Push to the remote repository:**
   ```powershell
   git push origin main
   ```

> [!NOTE]
> If you are prompted for credentials, you may need to use a Personal Access
> Token (PAT) if you haven't set up SSH.
