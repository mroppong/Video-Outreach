# Process Follow-ups SOP

## Goal
Identify leads who have not engaged with the initial reach-out within 3 days and send automated follow-up emails.

## Inputs
- Supabase `leads` table data.

## Tools
- `execution/process_followups.py`: The script that runs the logic.

## Workflow
1. **Run Script**: Execute `python execution/process_followups.py`.
2. **Filtering**: The script filters for leads whose `status` is not 'Replied', 'Lost', or 'Meeting Booked' and whose `last_contact_date` was 3+ days ago.
3. **Step 2 (Bumping)**: If the current `sequence_step` is 1, send "Did you see this?" and update to step 2.
4. **Step 3 (Break-up)**: If the current `sequence_step` is 2, send "One last thing" and update to step 3.

## Logs
- Success/Failure is printed to console.
- Updates are logged in Supabase `outreach_logs` table.

## Edge Cases
- **Missing Email**: Handled by `resend` error catch.
- **Date Parsing**: Uses `fromisoformat` and handles UTC/local comparisons.
