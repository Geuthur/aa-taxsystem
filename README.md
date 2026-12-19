<div align="center">

# 💰 AA Tax System

**Corporation and Alliance tax tracking for [Alliance Auth](https://gitlab.com/allianceauth/allianceauth).**
Track member payments from the corporation wallet, approve them automatically with filters or by hand, and see at a glance who has paid.

[![Release](https://img.shields.io/pypi/v/aa-taxsystem?label=release)](https://pypi.org/project/aa-taxsystem/)
[![Python](https://img.shields.io/pypi/pyversions/aa-taxsystem)](https://pypi.org/project/aa-taxsystem/)
[![Django](https://img.shields.io/pypi/frameworkversions/django/aa-taxsystem.svg?label=django)](https://pypi.org/project/aa-taxsystem/)
[![License](https://img.shields.io/github/license/geuthur/aa-taxsystem)](LICENSE)
<br>
[![Checks](https://github.com/Geuthur/aa-taxsystem/actions/workflows/autotester.yml/badge.svg)](https://github.com/Geuthur/aa-taxsystem/actions/workflows/autotester.yml)
[![codecov](https://codecov.io/gh/Geuthur/aa-taxsystem/graph/badge.svg?token=IGpkrAuv42)](https://codecov.io/gh/Geuthur/aa-taxsystem)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/Geuthur/aa-taxsystem/master.svg)](https://results.pre-commit.ci/latest/github/Geuthur/aa-taxsystem/master)
[![Translation status](https://weblate.geuthur.de/widget/allianceauth/aa-taxsystem/svg-badge.svg)](https://weblate.geuthur.de/engage/allianceauth/)
[![Discord](https://img.shields.io/discord/337275567487320064?label=discord)](https://discord.gg/WrHzA4rnxA)

[Features](#-features) · [Screenshots](#-screenshots) · [Installation](#-installation) · [Permissions](#-permissions) · [Settings](#%EF%B8%8F-settings) · [Updating](#-updating) · [Translations](#-translations)

![Administration](https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/administration.png)

</div>

______________________________________________________________________

## ✨ Features

|     | Area                | What you get                                                                                                                                          |
| :-: | :------------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🏢  | **Owners**          | Corporations and alliances, each with a fixed tax amount and tax period (days), wallet divisions and an update status per data section                |
| 💳  | **Payments**        | Payments are read from the corporation wallet journal. Filter sets (amount or reason, exact or contains) approve matching payments automatically      |
| ✅  | **Approval**        | Payments without a matching filter wait for a reviewer: approve, reject or undo. Custom payments can be added to a tax account by hand                |
| 🧾  | **Tax accounts**    | Per member: status (active, inactive, deactivated, missing), deposit, paid or unpaid, next due date and a history of deductions and payments          |
| 📊  | **Finance report**  | Monthly income, expenses and net result of the corporation wallet, income by category, wallet divisions and tax accounts by status, also per alliance |
| 👥  | **Members**         | Registered and unregistered members, alts, members who left (missing), removal of missing members                                                     |
| 🆓  | **Tax-free groups** | Alliance Auth groups whose members are not taxed                                                                                                      |
| 📜  | **History**         | Log of changes made in the administration                                                                                                             |

**Everywhere**

- 🔔 Notification for members with an unpaid tax, in Alliance Auth and by Discord direct message (with `aadiscordbot` or `discordproxy`)
- 🔕 Per-user setting to disable all notifications
- 🔄 Update status for every section, manual refresh from the frontend
- 🧭 Administration with all registered corporations and alliances
- 🌍 Translated into several languages via Weblate

## 📸 Screenshots

<table>
  <tr>
    <td align="center" colspan="2"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/financereport.png" alt="Finance Report" width="820"><br><b>Finance report</b></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/payments.png" alt="Payments" width="400"><br><b>Payments</b></td>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/paymentdetails.png" alt="Payment Details" width="400"><br><b>Payment details</b></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/filters.png" alt="Tax Filters" width="400"><br><b>Tax filters</b></td>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/taxfree.png" alt="Tax-free Groups" width="400"><br><b>Tax-free groups</b></td>
  </tr>
  <tr>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/administrationpaymentaccount.png" alt="Payment History of an Account" width="400"><br><b>Payment history of an account</b></td>
    <td align="center"><img src="https://raw.githubusercontent.com/geuthur/aa-taxsystem/master/docs/images/adminhistory.png" alt="Administration History" width="400"><br><b>Administration history</b></td>
  </tr>
</table>

## 📦 Installation

> [!IMPORTANT]
> **Requirements:** Alliance Auth **5.5** or newer, Python 3.12 to 3.14.
> AA Tax System also needs [django-esi](https://pypi.org/project/django-esi/) 9 or newer and [django-ninja](https://pypi.org/project/django-ninja/); both are installed automatically.

### 1. Install the package

Activate the virtual environment of your Alliance Auth, then:

```shell
pip install aa-taxsystem
```

### 2. Add the app to `local.py`

```python
INSTALLED_APPS += ["taxsystem"]
```

### 3. Add the scheduled tasks to `local.py`

```python
CELERYBEAT_SCHEDULE["AA Taxsystem :: Update All Tax System"] = {
    "task": "taxsystem.tasks.update_all_taxsytem",
    "schedule": 1800,  # every 30 minutes
}
CELERYBEAT_SCHEDULE["AA Taxsystem :: Sent out Notification"] = {
    "task": "taxsystem.tasks.check_account_deposit",
    "schedule": crontab(minute="0", hour="12"),  # daily 12:00 UTC
}
```

### 4. Migrate and collect static files

```shell
python manage.py migrate taxsystem
python manage.py collectstatic --noinput
```

### 5. Restart Alliance Auth

Restart your supervisor services (or containers) so the workers pick up the new tasks.

### 6. Give permissions and add owners

Give your members `taxsystem.basic_access` (see [Permissions](#-permissions)). A user with `create_access` adds a corporation first, then the alliance of that corporation. The wallet is read with a token of a character that has the role CEO, Director, Accountant or Junior Accountant.

> [!NOTE]
> An alliance is linked to the corporation of the character that adds it, so that corporation must already be registered.

<details>
<summary><b>Optional: own log file</b></summary>

Make sure Alliance Auth can write to the `log` folder.

```python
LOGGING["handlers"]["taxsystem_file"] = {
    "level": "INFO",
    "class": "logging.handlers.RotatingFileHandler",
    "filename": os.path.join(BASE_DIR, "log/taxsystem.log"),
    "formatter": "verbose",
    "maxBytes": 1024 * 1024 * 5,
    "backupCount": 5,
}
LOGGING["loggers"]["extensions.taxsystem"] = {
    "handlers": ["taxsystem_file", "console", "extension_file"],
    "level": "DEBUG",
}
```

</details>

## 🔐 Permissions

| Permission            | Who should get it      | Grants                                                               |
| :-------------------- | :--------------------- | :------------------------------------------------------------------- |
| `basic_access`        | All members            | Use the app (Can access the Tax System)                              |
| `create_access`       | Directors              | Add corporations and alliances                                       |
| `manage_own_corp`     | Corporation leadership | Manage the own corporation; unlocks the Administration for it        |
| `manage_corps`        | Admins                 | Manage all corporations; unlocks the Administration for corporations |
| `manage_own_alliance` | Alliance leadership    | Manage the own alliance; unlocks the Administration for it           |
| `manage_alliances`    | Admins                 | Manage all alliances; unlocks the Administration for alliances       |
| `admin_access`        | Admins                 | The whole Administration with all corporations and alliances         |

Permissions are given as `taxsystem.<permission>`. Access to the API and the pages to add a corporation or alliance needs `basic_access`, so give it to everyone who gets one of the other permissions. Permissions combine, a user sees everything any of their permissions allows.

## ⚙️ Settings

All settings are optional and go into `local.py`.

| Setting                                  | Default        | Description                                                                   |
| :--------------------------------------- | :------------- | :---------------------------------------------------------------------------- |
| `TAXSYSTEM_APP_NAME`                     | `"Tax System"` | Name of the app in the menu                                                   |
| `TAXSYSTEM_TASKS_TIME_LIMIT`             | `7200`         | Time in seconds after which a task times out                                  |
| `TAXSYSTEM_BULK_BATCH_SIZE`              | `500`          | Database rows per batch. Lower it (e.g. `250`) on `max_allowed_packet` errors |
| `TAXSYSTEM_NOTIFICATION_EXPIRATION_DAYS` | `1`            | Days after which a payment notification expires and is sent again             |

<details>
<summary><b>Advanced: stale time per section</b></summary>

Minutes after which a section counts as outdated and is fetched again:

```python
TAXSYSTEM_STALE_TYPES = {
    "wallet": 60,
    "division_names": 60,
    "divisions": 30,
    "members": 60,
    "payments": 15,
    "tax_accounts": 15,
    "deadlines": 1440,
}
```

</details>

## 🔄 Updating

```shell
pip install -U aa-taxsystem
python manage.py migrate taxsystem
python manage.py collectstatic --noinput
```

Then restart Alliance Auth. Check the [CHANGELOG](CHANGELOG.md) for breaking changes first.

## 🌍 Translations

[![Translations](https://weblate.geuthur.de/widget/allianceauth/aa-taxsystem/multi-auto.svg)](https://weblate.geuthur.de/engage/allianceauth/)

Help translate AA Tax System into your language on [Weblate](https://weblate.geuthur.de/engage/allianceauth/).

## 🤝 Contributing

Bug reports and ideas are welcome in the [issues](https://github.com/Geuthur/aa-taxsystem/issues). Before a pull request, please read the [contribution guidelines](CONTRIBUTING.md). A detailed [User Manual](docs/USER_MANUAL.md) is available as well.

If you like the app, you can support it here:

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/W7W810Q5J4)
