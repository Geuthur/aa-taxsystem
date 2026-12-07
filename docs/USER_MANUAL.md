# AA Tax System - User Manual

## Table of Contents

1. [Introduction](#introduction)
1. [Getting Started](#getting-started)
1. [Adding Owners](#adding-owners)
1. [Payment System](#payment-system)
1. [Filter System](#filter-system)
1. [Account Management](#account-management)
1. [Administration](#administration)
1. [FAQ](#faq)

______________________________________________________________________

## Introduction

The AA Tax System is a payment management system for Alliance Auth that allows corporations and alliances to manage member contributions and taxes. It reads member payments from the corporation wallet, approves them automatically with filters or by hand, deducts the tax per tax period and shows who has paid.

### Key Features

- **Multi-Owner Support**: Manage both Corporations and Alliances
- **Automated Payment Processing**: Filter sets approve matching payments automatically
- **Manual Approval Workflow**: Reviewers approve or reject payments without a matching filter
- **Payment Tracking**: Payments, deposit, next due date and an account history per member
- **Dashboard**: Tax settings, wallet divisions, update status and payment statistics per owner
- **Member Management**: Registered and unregistered corporation members, alts and members who left
- **Tax-Free Groups**: Members of chosen Alliance Auth groups are not taxed
- **Notifications**: Members with an unpaid tax get a notification in Alliance Auth and on Discord

______________________________________________________________________

## Getting Started

### Prerequisites

- Alliance Auth installation with the app installed and the scheduled tasks set up (see the README)
- A character with the corporation roles the wallet access needs (see [Adding a Corporation](#adding-a-corporation))
- Appropriate permissions assigned to your character

### Required Permissions

- `taxsystem.basic_access` - Basic access to view tax system
- `taxsystem.manage_own_corp` - Manage your own corporation (also unlocks the Administration for the own corporation)
- `taxsystem.manage_corps` - Manage all corporations (also unlocks the Administration for corporations)
- `taxsystem.manage_own_alliance` - Manage your own alliance (also unlocks the Administration for the own alliance)
- `taxsystem.manage_alliances` - Manage all alliances (also unlocks the Administration for alliances)
- `taxsystem.admin_access` - Overall permission: access the whole Administration (all corporations and alliances)
- `taxsystem.create_access` - Add new corporations/alliances

The API and the pages to add a corporation or alliance need `basic_access` as well, so give it to everyone who gets one of the other permissions.

### Menu

- **Overview**: All owners you can see
- **Account Overview**: Your own tax accounts
- **Settings**: Your notification setting and the update status of the owners you manage
- **Add Corporation** / **Add Alliance** (right, needs `create_access`)
- **Administration** (right, needs one of the manage or admin permissions)

______________________________________________________________________

## Adding Owners

### Adding a Corporation

1. Click **Add Corporation** in the menu (needs `create_access`)
1. Log in with ESI using a character of the corporation you want to add and grant all requested scopes
1. System will automatically:
   - Add the corporation to the tax system (or re-activate it if it is already registered)
   - Write an entry to the Administration history
   - Queue the first update: division names, divisions, wallet, members, payments, tax accounts and deadlines

The scopes are `esi-corporations.read_corporation_membership.v1`, `esi-corporations.track_members.v1`, `esi-characters.read_corporation_roles.v1`, `esi-wallet.read_corporation_wallets.v1` and `esi-corporations.read_divisions.v1`.

The roles are checked when the data is updated, not when the corporation is added. The app uses a token of a character of the corporation that has the role:

- Wallet journal and wallet divisions: CEO, Director, Accountant or Junior Accountant
- Division names and members: CEO or Director

If no token with the needed role is found, the update of that section fails and the owner shows a token error.

### Adding an Alliance

1. Add the corporation of your character first (see above)
1. Click **Add Alliance** in the menu (needs `create_access`)
1. Log in with ESI using a character of that corporation, which must be in the alliance
1. System will automatically:
   - Add the alliance to the tax system (or re-activate it if it is already registered)
   - Link it to the corporation of the character you used. You do not choose a corporation, and the corporation must already be registered
   - Write an entry to the Administration history
   - Queue the first update: tax accounts, payments and deadlines

An alliance has no wallet of its own. Its payments are read from the wallet journal of the linked corporation, and its tax accounts belong to every Auth user with a character in the alliance. The Members tab and the wallet divisions exist only for corporations.

### Owner Overview

The Overview page lists all corporations and alliances you can see. You see all of them with `manage_corps` / `manage_alliances`, otherwise the corporations and alliances of your characters. A search field and a type filter narrow the list. Each card shows:

- **Portrait and name** with a type badge (Corporation or Alliance)
- **Open Invoices**: Payments waiting for review (only counted for users who manage corporations or alliances, otherwise 0)
- **Buttons**:
  - **Account**: Your tax account of this owner
  - **Payments**: All payments you may see
  - **My Payments**: Your own payments and account history
  - **Manage**: Management dashboard (only with manage permissions for this owner; pulses when the last update failed)

______________________________________________________________________

## Payment System

### How Payments Work

The Tax System tracks member contributions through the ESI wallet journal. When a member sends ISK to the corporation wallet (a player donation in any wallet division), the system:

1. **Detects the transaction** via ESI sync, if the sender is a character (main or alt) of an Auth user with a tax account at the owner. The payment is created as **Pending**.
1. **Applies the filters** of the owner on the next tax account update
1. **Routes for approval**:
   - **Auto-Approved**: Matches an enabled filter set → approved by "System" and credited
   - **Requires Auditor**: No filter match → a reviewer has to approve or reject it
1. **Updates the deposit** of the tax account when a payment is approved
1. **Logs every step** in the payment history and the account history

### Payment Status

- **Pending**: New payment, not yet checked against the filters
- **Requires Auditor**: No filter matched, waiting for a reviewer
- **Approved**: Credited to the deposit of the tax account
- **Rejected**: Not credited (the ISK stays in the wallet; the app does not return it)

Payments approved by a filter are **Approved** with the reviser "System". They count as **Automatic** in the statistics, payments approved by a user as **Manual**.

### Deposit, Last Payment & Next Due

The tax is deducted from the **deposit** of every active account once per tax period. Approved payments increase the deposit. The first period of a new or reset account is free. Each account displays:

- **Last Payment**: Start of the current tax period: when the account was created or reset, or when the tax was last deducted. It is not the date of the last ISK transfer
- **Next Due**: Last Payment plus the tax period of the owner. Not shown for tax-free, inactive, deactivated and missing accounts

An account counts as **Paid** if the deposit covers at least one tax amount, or if the current tax period has not run out and the deposit is not negative.

### Viewing Your Payments

Members can view their own payment history:

1. Navigate to **Overview** and click **My Payments** on the card of the owner (or **My Payments** on your account card in **Account Overview**)
1. The page **My Invoices & Payments** has two tabs:
   - **Payments**: Date, amount, wallet division, status, reason and reviser of your payments
   - **Account History**: Every change of your deposit with type, amount, balance before and after and details

No special permissions are needed. For the current state of your account (deposit, paid or unpaid, next due), use **Account Overview** (see [Account Management](#account-management)).

### Payment Statistics

The management dashboard shows under **System Statistics**:

- **Pending**: Payments that are pending or require a reviewer
- **Approved**: Approved payments
- **Automatic**: Payments approved by a filter
- **Manual**: Payments approved by a user
- **Active Accounts**
- **Unpaid Accounts**: Active accounts that have not paid. Members of tax-free groups are not counted

______________________________________________________________________

## Filter System

### What are Filters?

Filters are automated rules that determine which payments are approved automatically without a reviewer. This reduces the work for routine, expected payments.

### Filter Types

1. **Amount**: Matches the amount of the payment
1. **Reason**: Matches the reason of the wallet transaction

Both types can match **Exact** or **Contains**.

### Filter Sets

Filters are organized into **Filter Sets**, groups of related filters. A filter set has a name and an optional description. New sets are enabled. A disabled set or a set without filters never matches. The management dashboard can not enable, disable or edit a set; delete it and create it again instead.

### Creating Filters

**Requirements**:

- Corporation: `taxsystem.manage_own_corp` or `taxsystem.manage_corps`
- Alliance: `taxsystem.manage_own_alliance` or `taxsystem.manage_alliances`

1. Navigate to **Overview** → **Manage** → tab **Filters**
1. **Create a Filter Set** (if needed):
   - Click **Add Filter Set**
   - Enter a name (e.g., "Monthly Dues")
   - Add a description (optional)
1. **Add Filters to the Set**:
   - Click **Add Filter**
   - Select the filter set
   - Choose filter type (Reason or Amount)
   - Choose match type (Exact Match or Contains)
   - Enter value:
     - **Amount**: `100000000` (100 million ISK)
     - **Reason**: `Monthly Tax` or `Corp Tax`
   - Click **Create**

Filter set names and filter values must be unique. The same filter can not be added twice.

### Example Filter Configuration

**Scenario**: Monthly 100M ISK corporation tax with "Corp Tax" payment reason

```
Filter Set: "Monthly Corporation Tax"
├── Amount Filter: 100000000 ISK
└── Reason Filter: "Corp Tax"
```

**Result**: Any payment of exactly 100M ISK with "Corp Tax" as reason will be approved automatically.

### How Filtering Works

On every tax account update the system checks the open payments (pending or requiring a reviewer):

1. Each **enabled** filter set is applied on its own
1. **All filters** of a set must match the payment (AND logic). A payment that matches any enabled set is approved
1. If matched → **Approved** by "System" → credited to the deposit
1. If not matched → **Requires Auditor** → a reviewer must decide

### Managing Filters

- **Delete Filter**: Remove a single filter rule (with confirmation)
- **Delete Filter Set**: Remove the whole set with its filters (with confirmation)

Filter changes apply to payments checked after the change. Payments that were already approved or sent to a reviewer stay as they are.

______________________________________________________________________

## Account Management

### Account View

**Account Overview** in the menu lists your tax accounts, one card per owner. A card shows:

- **Owner**: Corporation or Alliance, with the account status
- **Paid / Unpaid / Tax-Free**: Badge of the payment state
- **Linked Character**: Your main character
- **Current Balance**: The deposit
- **Tax Rate**: Tax amount per tax period
- **Next Due** and **Last Payment**: See [Deposit, Last Payment & Next Due](#deposit-last-payment--next-due)
- **Joined** and **Last Login**: Corporation accounts only, from the member tracking
- **Notice**: A note on the account, if there is one
- **Buttons**: **My Payments**, **Payments** and the count of open invoices

A search field and a type filter narrow the cards.

### Accessing Your Account

1. Navigate to **Account Overview** (or click **Account** on an owner card in the Overview)
1. View your personal account details
1. No special permissions required

### How Accounts Are Created

Tax accounts are created automatically on the tax account update for every Auth user with a main character who has at least one character in the corporation or alliance. If the main character is in the owner, the account is **Active** and the first tax period is free.

### Account Status Types

- **Active**: The main character is in the corporation or alliance. The tax is deducted
- **Inactive**: Only alts of the user are in the corporation or alliance. No tax is deducted
- **Deactivated**: Switched off by a manager. No tax is deducted, a "Tax Not Deducted" entry is written once per tax period
- **Missing**: The user has no character left in the corporation or alliance. If a missing user returns with the main character, the account is reset (deposit 0, first period free)

### Tax-Free Accounts

Active accounts of users who are in a tax-free group (see [Tax-Free Groups](#tax-free-groups)) show **Tax-Free**. No tax is deducted, a "Tax Not Deducted" entry is written once per tax period, and the user gets no notification.

### Deposit

The deposit (**Current Balance**) is the sum of approved payments minus the tax deducted so far. It becomes negative when the tax is deducted without enough ISK on the account.

**Example**:

- Tax Amount: 100M ISK per period
- You paid: 300M ISK (approved)
- Deposit: 300M ISK
- Covers: 3 tax periods; every period 100M ISK is deducted

### Notifications

Once a day (the `check_account_deposit` task, see the README) the app notifies every user with an **Active** account that is unpaid and not tax-free:

- The message is the `tax_message` of the owner, followed by the owner, the deposit and a link to the Account Overview
- It is sent as Alliance Auth notification and, if the user has a linked Discord account, as direct message via `aadiscordbot` or `discordproxy`
- A user is notified again only after `TAXSYSTEM_NOTIFICATION_EXPIRATION_DAYS` (default 1 day)
- Every user can switch off all notifications under **Settings** → **Disable all notifications**

______________________________________________________________________

## Administration

The Administration lists registered (player) corporations and alliances. Access depends on the owner type:

- `taxsystem.admin_access` (overall): all corporations and all alliances.
- `taxsystem.manage_corps`: the Administration with all corporations (no alliances).
- `taxsystem.manage_alliances`: the Administration with all alliances (no corporations).
- `taxsystem.manage_own_corp`: the Administration with only the corporation of your main character.
- `taxsystem.manage_own_alliance`: the Administration with only the alliance of your main character.
- Permissions combine: you see the union of everything your permissions allow. Owners you may not administer return 403.

Superusers have all of this implicitly. Global update tasks and every forced refresh remain superuser-only.

### Management Dashboard

**Requirements**:

- Superuser: Access to all
- Corporation: `taxsystem.manage_own_corp` or `taxsystem.manage_corps`
- Alliance: `taxsystem.manage_own_alliance` or `taxsystem.manage_alliances`

Open it with **Manage** on the owner card. The dashboard provides:

1. **Tax Configuration**

   - Tax amount and tax period (days), changed with **Tax Settings**
   - Each change is written to the Administration history

1. **Total Wallet Balance** (corporations)

   - Total balance of all wallet divisions
   - **View Divisions**: Division names, balances and share of each division

1. **30-Day Activity**

   - Total volume of the wallet journal of the last 30 days (corporations)

1. **Update Status**

   - Synchronized, Pending, Token Error or Sync Error
   - The sections and their last update are listed under **Settings** → **Owners Update Status**

1. **System Statistics**

   - See [Payment Statistics](#payment-statistics)

Below the cards the tabs **Tax Accounts**, **Members** (corporations only), **Filters**, **Groups** and **History** are available.

### Tax Accounts

View and manage all member tax accounts of the owner. A search field and the filter All / Paid / Unpaid narrow the list.

- **Account Information**: Character, status, deposit
- **Paid**: Paid, Unpaid or Tax-Free
- **Next Due**: Expected next tax deduction
- **Actions**:
  - **Payment History & Activities**: The payments and the account history of the member
  - **Add Custom Payment**
  - **Switch Account Status**: Switch between Active and Deactivated

### Members

Corporations only. Lists the members of the corporation from the ESI member tracking:

- **Character**: With the number of alts and the number of payments waiting for review
- **Status**: Active, Missing, Unregistered (no Auth account) or alt
- **Joined**: When they joined the corporation
- **Actions**:
  - **Payment History & Activities**
  - **Delete**: Only for members with the status Missing. The deletion is written to the Administration history

### Tax-Free Groups

Members of the assigned Alliance Auth groups are not taxed.

1. Open the tab **Groups**
1. Click **Add Tax-Free Group**
1. Enter a name and select one or more Auth groups
1. Click **Create**

A group can be deleted with a reason. Both actions are written to the Administration history.

### Administration History

The tab **History** lists the changes made in the management of the owner: date, admin, target, action and comment. Targets are tax account, corporation, filter, filter set, payment, settings and group.

### Approving Payments

**Requirements**:

- Corporation: `taxsystem.manage_own_corp` or `taxsystem.manage_corps`
- Alliance: `taxsystem.manage_own_alliance` or `taxsystem.manage_alliances`

1. Click **Payments** on the owner card
1. Look for payments with the status **Requires Auditor** (or **Pending**)
1. For each payment, use the buttons in the row (**View Details** shows the payment, the account and the audit history):
   - **Approve**: Credit to the deposit of the member
   - **Reject**: Do not credit, with a reason
   - **Undo**: Set an approved or rejected payment back to Pending. An approved payment is taken from the deposit again
   - **Delete**: Only for custom payments added by hand. Payments imported from the wallet can not be deleted. If the payment was approved, it is taken from the deposit again

To process several payments at once, select them and use **Approve**, **Reject**, **Undo** or **Delete** in the toolbar.

Users without manage permissions see only their own payments on this page, without the action buttons.

### Manual Payment Entry

Managers can add custom payments:

1. Navigate to **Manage** → tab **Tax Accounts**
1. Find the member account
1. Click **Add Custom Payment**
1. Enter:
   - Amount (ISK, whole number, at least 1)
   - Reason / Comment (required)
1. The payment is approved and credited at once

______________________________________________________________________

## FAQ

### For Members

**Q: How do I pay my corporation tax?**\
A: Send ISK to your corporation (player donation) from one of your characters that is linked to your Auth account. The system detects it on the next update. The reason of the transaction matters if the manager uses reason filters.

**Q: Why is my payment still pending?**\
A: Either it was not checked yet (the payment update runs regularly) or it did not match any automatic approval filter and has to be approved by a manager.

**Q: Where can I see my payment history?**\
A: Navigate to Overview → My Payments on the card of the owner.

**Q: What does "Next Due" mean?**\
A: It shows when the next tax period starts and the tax is deducted from your deposit. It helps you plan ahead.

### For Auditors/Managers

**Q: How do I reduce manual payment approvals?**\
A: Set up filters for common payment amounts and reasons. This allows the system to approve routine payments automatically.

**Q: Can I retroactively approve old payments?**\
A: Yes, pending payments remain in the system until approved or rejected. You can process them at any time.

**Q: What happens if a member leaves the corporation?**\
A: Their tax account gets the status "Missing" and no tax is deducted any more. The account and its history stay. In the Members tab you can delete the missing member.

**Q: How often does the system sync with ESI?**\
A: The scheduled task `update_all_taxsytem` (every 30 minutes in the README) updates the sections that are outdated. By default wallet and members count as outdated after 60 minutes, payments and tax accounts after 15 minutes (`TAXSYSTEM_STALE_TYPES`). Managers can trigger an update in **Settings** → **Owners Update Status**; a forced refresh is superuser-only.

**Q: Can I export payment data?**\
A: No, the app has no data export.

### For Executives

**Q: What's the difference between Corporation and Alliance tax systems?**\
A: The tax accounts, payments and filters work the same way. An alliance has no wallet of its own: its payments are read from the wallet of the linked corporation, and its accounts belong to all users with a character in the alliance.

**Q: How do I set the tax amount?**\
A: Open the management dashboard and click **Tax Settings**. Enter the tax amount and the tax period in days. This applies to all members of the owner.

**Q: Can different members have different tax amounts?**\
A: No, all members of an owner pay the same tax amount and period. Exceptions are possible with tax-free groups, custom payments or by deactivating an account.

______________________________________________________________________

## Support & Troubleshooting

### Common Issues

**Payments not appearing:**

- Check ESI token validity: a character with the needed role must still have a valid token (see the update status under Settings)
- Verify wallet and payment sync have completed
- Only player donations are read; the sender must be a character of an Auth user with a tax account at the owner
- For alliances the donation must reach the wallet of the linked corporation

**Cannot access management dashboard:**

- Verify you have required permissions
- Confirm the corporation or alliance was added to the tax system
- The management dashboard needs the manage permission for this owner (`manage_own_*` only covers the owner of your main character)

**Filter not working:**

- Ensure filter set is enabled
- Verify the amount or reason matches (exact match or contains)
- All filters of a set must match the same payment
- Check filter hasn't been deleted
- Filters are applied on the tax account update, not at the moment of the transfer

### Getting Help

- Check Alliance Auth logs for errors
- Check the update status of the owner under Settings
- Contact your Alliance Auth administrator
- Submit issues on GitHub: [github.com/Geuthur/aa-taxsystem](https://github.com/Geuthur/aa-taxsystem)

______________________________________________________________________

## Glossary

- **Owner**: Corporation or Alliance being managed
- **Tax Account**: Account of a member at an owner, with deposit, status and history
- **Auditor**: User with permission to approve/reject payments
- **Filter**: Automated rule for payment approval
- **Deposit**: Approved payments minus the tax deducted so far (shown as Current Balance)
- **Last Payment**: Start of the current tax period
- **Next Due**: Start of the next tax period
- **Tax-Free Group**: Alliance Auth group whose members are not taxed
- **Division**: Corporation wallet division (1-7)

______________________________________________________________________

*Last Updated: December 2026*
