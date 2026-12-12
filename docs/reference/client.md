# Client

Import `CHSUSchedule` from `chsu_schedule`. Its request methods support
synchronous and asynchronous calls. The reference shows the asynchronous
implementation signatures. In synchronous mode, each method returns the
described result directly. See the [quick start](../quickstart.md) for examples
of both modes.

::: chsu_schedule.client.client.CHSUSchedule
    options:
      heading_level: 2

## HTTP session

Import `Session` from `chsu_schedule.client`. Use this lower-level
asynchronous HTTP session to request JSON from timetable endpoints directly.

::: chsu_schedule.client.session.Session
    options:
      heading_level: 3
