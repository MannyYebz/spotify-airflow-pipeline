# Spotify Data Pipeline — Project Notes

## 1. Project Overview

The goal of this project is to take my existing Spotify analytics project and turn it into a more realistic, automated data pipeline.

Instead of manually running Python scripts whenever I want Spotify data, I want to build a system that can automatically:

1. Fetch data from the Spotify API.
2. Orchestrate when and how the pipeline runs.
3. Keep track of pipeline execution and failures.
4. Store the collected data reliably.
5. Prepare the data for future analytics and machine learning work.

The bigger purpose of this project is not just to make the pipeline work. I want to understand **why each component exists, what problem it solves, and how the components communicate with one another.**

---

# 2. Current High-Level Architecture

```text
                    ┌─────────────────┐
                    │   Spotify API   │
                    └────────┬────────┘
                             │
                             │ API Request
                             ▼
                    ┌─────────────────┐
                    │  Python Code    │
                    │  fetch_data.py  │
                    └────────▲────────┘
                             │
                             │ Task
                             │
                    ┌────────┴────────┐
                    │     Airflow     │
                    │  Orchestrator   │
                    └───────┬─────────┘
                            │
              ┌─────────────┴─────────────┐
              │                           │
              ▼                           ▼
       ┌─────────────┐             ┌─────────────┐
       │    Redis    │             │ PostgreSQL  │
       │ Dispatch /  │             │   Airflow   │
       │ Messaging   │             │  Metadata   │
       └─────────────┘             └─────────────┘

                             │
                             │ Spotify data
                             ▼
                      ┌─────────────┐
                      │     S3      │
                      │  Data Lake  │
                      └─────────────┘
```

---

# 3. What Each Component Does

## Spotify API

Spotify is the **data source**.

My Python code authenticates with Spotify and requests information such as listening history, tracks, artists, or other Spotify data that I want to analyze.

Spotify does not control the pipeline. It simply provides the data when my application requests it.

---

## Python

Python contains the actual logic that performs the work.

For example:

```text
Authenticate with Spotify
        ↓
Request Spotify data
        ↓
Receive JSON response
        ↓
Clean / organize the data
        ↓
Save the data
```

Airflow does not replace this Python code.

Airflow tells the Python code **when it should run and in what order tasks should happen.**

---

## Airflow

Airflow is the **orchestrator** of the pipeline.

Its job is to manage the workflow.

Airflow answers questions such as:

* When should the Spotify data be collected?
* Which task should run first?
* Which task depends on another task?
* Did a task succeed?
* Did a task fail?
* Should the task be retried?
* When should the pipeline run again?

The workflow is defined through a **DAG**.

Example:

```text
fetch_spotify_data
        ↓
validate_data
        ↓
store_data
```

Airflow coordinates these steps rather than performing all of the business logic itself.

---

## Redis

Redis is being used as the **fast messaging / dispatch layer** in the current Airflow architecture.

Its role is related to coordinating work between parts of the distributed Airflow system.

A useful mental model for now is:

```text
Airflow decides work needs to happen
              ↓
Redis helps communicate / dispatch that work
              ↓
The work gets executed
```

Redis is very fast because it primarily works in memory.

I should continue refining my understanding of exactly how Redis participates in the execution architecture as I work deeper into the project.

---

## PostgreSQL

PostgreSQL stores **Airflow's metadata**.

It does **not** primarily store the Spotify dataset.

Instead, it stores information about Airflow itself.

Examples include:

* DAG runs
* task runs
* whether tasks succeeded or failed
* scheduling information
* execution history
* Airflow configuration/state

A useful mental model is:

> PostgreSQL is Airflow's memory.

If I want to know what happened during previous pipeline runs, PostgreSQL helps Airflow maintain that history.

---

## Amazon S3

S3 is the **data lake / persistent storage layer** for the Spotify data.

This is where the actual datasets collected from Spotify can live.

For example:

```text
s3://spotify-data/raw/2026/08/19/listening_history.json
```

S3 is different from PostgreSQL.

```text
PostgreSQL
    → Information ABOUT the pipeline

S3
    → Data produced BY the pipeline
```

This separation is important.

---

# 4. Current Pipeline Mental Model

The way I currently understand the system is:

```text
1. Airflow determines that the Spotify pipeline should run.

2. Airflow coordinates the tasks required for that run.

3. Redis participates in dispatching / communicating work
   inside the Airflow execution architecture.

4. My Python code authenticates with Spotify.

5. Python sends a request to the Spotify API.

6. Spotify returns the requested data.

7. Python processes the returned data.

8. The Spotify dataset is written to S3.

9. PostgreSQL records information about what happened
   during the Airflow run.

10. Airflow uses that metadata to understand whether
    the pipeline succeeded, failed, or needs to retry.
```

---

# 5. Important Distinction

One thing I want to keep clear throughout this project is the difference between:

### Orchestration

Airflow decides:

```text
WHEN
WHAT ORDER
WHAT DEPENDS ON WHAT
WHAT HAPPENS AFTER FAILURE
```

### Computation

Python performs:

```text
FETCH
TRANSFORM
VALIDATE
PROCESS
```

### Storage

S3 stores:

```text
THE ACTUAL SPOTIFY DATA
```

PostgreSQL stores:

```text
INFORMATION ABOUT AIRFLOW AND PIPELINE EXECUTION
```

Redis helps with:

```text
FAST COMMUNICATION / DISPATCHING INSIDE THE EXECUTION SYSTEM
```

---

# 6. Why I Am Building It This Way

The point of introducing these technologies is not to make a simple Spotify project unnecessarily complicated.

The goal is to understand how a larger production-style data system separates responsibilities.

Instead of one Python script doing everything:

```text
fetch → process → save → track → retry → schedule
```

different parts of the system are responsible for different jobs.

That separation should make the system easier to:

* automate
* monitor
* debug
* scale
* recover from failures
* extend later

---

# 7. Current Technology Stack

| Component   | Responsibility                         |
| ----------- | -------------------------------------- |
| Spotify API | Data source                            |
| Python      | Data extraction and processing         |
| Airflow     | Workflow orchestration                 |
| Redis       | Fast messaging / task dispatch layer   |
| PostgreSQL  | Airflow metadata and execution history |
| Amazon S3   | Persistent Spotify data storage        |

This table should change as the architecture changes.

---

# 8. Questions I Should Be Able to Answer

As I build the project, I want to eventually be able to answer these without memorizing definitions:

### Architecture

* Why am I using Airflow instead of a cron job?
* What exactly happens when an Airflow DAG starts?
* Why does Airflow need PostgreSQL?
* Why does the Spotify data belong in S3 instead of the Airflow PostgreSQL database?
* What role does Redis play?
* What happens if Redis goes down?
* What happens if PostgreSQL goes down?
* What happens if Spotify's API is temporarily unavailable?
* What happens if my Python extraction code crashes halfway through?

### Design

* Why separate orchestration from computation?
* Why separate metadata storage from data storage?
* Why use S3 instead of saving everything locally?
* Which components are stateful?
* Which components could be replaced?
* What would become a bottleneck if the amount of data increased dramatically?

---

# 9. Current Progress

Update this section whenever I work on the project.

### Completed

* [ ] Existing Spotify analytics application works
* [ ] Spotify authentication works
* [ ] Spotify data can be fetched with Python
* [ ] Airflow environment is running
* [ ] Spotify extraction connected to Airflow
* [ ] Data written to S3
* [ ] Pipeline retries tested
* [ ] Failure handling tested
* [ ] Pipeline verified end-to-end

### Currently Working On

**Current task:**

> Add what I am currently building here.

**What I think is happening:**

> Explain the current step in my own words.

**What I don't understand yet:**

> Write down anything that still feels unclear.

---

# 10. Things I Learned

I should update this section in my own words rather than copying definitions.

### Example

**Airflow**

My understanding:

> Airflow does not fetch Spotify data itself. It coordinates my Python tasks and keeps track of when those tasks should run and whether they succeeded.

**PostgreSQL**

My understanding:

> PostgreSQL acts like Airflow's memory. It stores information about DAG runs and task execution rather than being the main storage location for my Spotify dataset.

**Redis**

My understanding:

> Redis is currently part of the communication/dispatch mechanism in the distributed Airflow architecture. I still want to understand this component more deeply.

**S3**

My understanding:

> S3 is where I persist the actual Spotify datasets so that the data exists independently of the individual Airflow run.

---

# 11. Architecture Decisions

Whenever I make an important decision, document it here.

## Decision 001 — Use Airflow

**Problem:**
I need the Spotify pipeline to run automatically and reliably.

**Decision:**
Use Apache Airflow for orchestration.

**Why:**
Airflow gives me scheduling, dependencies, retries, logging, and visibility into pipeline execution.

**Alternative considered:**
Cron.

**Why Airflow instead:**
Cron can schedule scripts, but it does not provide the same workflow management and observability.

---

# 12. Future Ideas

These are possibilities, not things that belong in the architecture yet.

* Transform Spotify data into analytics-ready tables
* Add data quality checks
* Add Spark if the processing requirements justify it
* Build analytical datasets
* Add machine learning
* Add monitoring
* Add a dashboard
* Package parts of the project
* Containerize/deploy the completed system

**Rule:** Do not introduce a technology simply because it sounds impressive. Every new component should solve a specific problem.

---

# 13. Project Philosophy

For this project, my goal is:

> **Understand the system, not just make the system run.**

For every technology I add, I should be able to explain:

1. What problem existed?
2. Why did I introduce this component?
3. What does it communicate with?
4. What data moves through it?
5. What would happen if I removed it?
6. What alternative could I have used?
7. What trade-off did I make by choosing it?

If I cannot explain those questions, I probably do not understand that part of the architecture deeply enough yet.
