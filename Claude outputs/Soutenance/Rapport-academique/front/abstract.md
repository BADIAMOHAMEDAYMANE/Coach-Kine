# Abstract

This report presents Coach-Kine, a web application for monitoring home-based rehabilitation exercises, designed in thirty days (2 November to 20 December 2026) by six first-year Master's students in Artificial Intelligence and Data Science. Patients film themselves performing an exercise; the system estimates body pose frame by frame, computes joint angles, counts repetitions and flags execution errors, which the physiotherapist then reviews in a dedicated interface. Two exercises are covered: the squat and arm abduction.

The study covers the context and the state of the art, the design (interface contracts frozen on the second day, data model, UML diagrams), the technical study and the implementation: a Next.js frontend on Vercel, a FastAPI backend and a PostgreSQL database on an Azure virtual machine, a continuous-integration pipeline in which six jobs gate deployment, and monitoring with Prometheus and Grafana. The analysis relies on MediaPipe Pose, on expert rules and on a random forest trained on the REHAB26 dataset, which contains five participants filmed from three angles.

The results are mixed. Repetition counting is accurate on a previously unseen person, but error classification remains modest, with a macro F1 of 0.43 for the squat and 0.44 for arm abduction against a target of 0.80, which is not reached. The report separates what was measured from what was not: analysis time on the hosted machine, a user test and a review of the feedback messages by a physiotherapist were not carried out. Coach-Kine is a demonstration project, not a validated medical device.

**Keywords:** pose estimation, physiotherapy, home rehabilitation, MediaPipe, random forest, leave-one-person-out evaluation, MLOps, REHAB26.
