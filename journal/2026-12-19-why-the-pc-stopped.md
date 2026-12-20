# Why the PC stopped uncleanly (October to December 2026)

The owner asked on 12-19 for a read-only look at the crash records. Four unclean stops since 10-01, of two kinds:

| When | What | Power | AMD display driver |
|---|---|---|---|
| 10-25 10:48 | hibernation failed (resume error 0xC0000411) | battery | 32.0.32015.7029 |
| 11-27 between 18:21 and 18:40 | bugcheck 0x19C (p1 0x50), dump not written | charger at the last reading | 32.0.32029.2010 |
| 12-16 23:03 | bugcheck 0x119 (p1 0x10), `dxgmms2!VidSchiProcessIsrHwQueuePageFaulted` | charger | 32.0.32029.2010 |
| 12-17 22:54 | hibernation failed; booted 23:55:58 | battery | 32.0.32029.2010 |

- The two bugchecks: both with the screen off, on the driver installed 11-20. The display driver is likely, not proven:
  the dump (`121626-20562-01.dmp` in Windows' Minidump folder) needs an administrator to open. The driver was replaced
  12-18 01:06 by 32.0.32031.5009.
- The two hibernations: asleep on battery, moved to hibernate for "Standby Battery Budget Exceeded"; three others of the
  same kind worked. No cause found.
- None of: planned restarts near them, WHEA, low memory, Display 4101. The rehearsal held about 4 GiB on 12-16.

**Owner, 12-19: "ok, lets assume new drivers fixed the problem. will resume investigation with admin powershell if crash is
again".** Then: the dumps in Minidump and LiveKernelReports from an administrator PowerShell, 12-16's first. The new
driver does not by itself explain the failed hibernations; long runs belong on the charger.
