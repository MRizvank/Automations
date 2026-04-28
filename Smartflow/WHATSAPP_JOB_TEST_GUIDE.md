# WhatsApp Job Test Guide

## Status: ✅ READY TO TEST

### What Was Fixed

1. **Added main guard** to `whatsapp_job.py` so it can be run directly
2. **Created test image** (`jobs/image.jpg`) for the job to send
3. **Verified dependencies**: Playwright is installed and working

### How to Run the Test

#### Option 1: Run as a module (recommended)

```bash
cd c:\Users\Finsera\Desktop\git\Automations\Smartflow
python -m jobs.whatsapp_job
```

#### Option 2: Run from main.py

```bash
python main.py
```

### Test Requirements

The WhatsApp job performs browser automation using Playwright and requires:

1. **WhatsApp Web Authentication**
   - First run will open a browser and show a QR code
   - Scan the QR code with your phone
   - The session will be saved in `session.json` for future runs
   - Subsequent runs will use the saved session

2. **Valid WhatsApp Group**
   - Update the `group_name` parameter in `whatsapp_job.py` to match your actual group
   - Default: `"Your Group Name"` (won't work - needs real group)

3. **Image File**
   - The test image has been created at `jobs/image.jpg`
   - You can replace it with any image file

### What the Job Does

1. Opens WhatsApp Web in a Chromium browser
2. Searches for the specified group
3. Attaches the image
4. Sends the image

### How to Test Properly

#### Step 1: Update Group Name

Edit `jobs/whatsapp_job.py` and change:

```python
send_image_to_group(
    group_name="Your Group Name",  # ← Change to your actual group
    image_path="image.jpg"
)
```

#### Step 2: Run the Test

```bash
python -m jobs.whatsapp_job
```

#### Step 3: Handle QR Code (First Time Only)

- A browser will open to https://web.whatsapp.com
- Scan the QR code with your phone
- The session will be saved automatically

#### Step 4: Verify Success

- Check your WhatsApp group to confirm the image was sent
- The console should show: `✅ WhatsApp image sent successfully`

### Troubleshooting

| Issue                        | Solution                                                              |
| ---------------------------- | --------------------------------------------------------------------- |
| "No module named 'services'" | Run from Smartflow root directory using `python -m jobs.whatsapp_job` |
| Browser doesn't open         | Playwright might need to install browsers: `playwright install`       |
| "Group not found"            | Verify the exact group name matches what's in WhatsApp                |
| "Element not found"          | WhatsApp Web interface may have changed; update selectors             |

### Notes

- The browser runs in headless=False mode (visible)
- Sessions are cached in `session.json` to avoid repeated QR code scans
- Includes 2-second delays between actions for stability

## Current Test Status

✅ Module imports working
✅ Test image created
✅ Main guard added
⏳ Awaiting browser automation (currently running)
