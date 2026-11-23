
# Use Case Specification

## Project
WhatsApp Based AI Chatbot for Traffic Law Information and Violation Assistance

## 1. Actors

### 1. WhatsApp User
A person who asks questions about Sri Lankan traffic laws through WhatsApp.

### 2. Administrator
A person responsible for maintaining and updating the traffic law knowledge base.

### 3. WhatsApp Cloud API
An external service that receives and delivers WhatsApp messages.

### 4. AI/RAG System
The intelligent component responsible for understanding questions, retrieving legal information and generating answers.

## 2. Main Use Cases

### UC-01: Ask Traffic Law Question
Actor: WhatsApp User

Description:
The user sends a traffic-related question through WhatsApp.

### UC-02: Understand User Question
Actor: AI/RAG System

Description:
The system processes the user's natural language question and identifies its meaning.

### UC-03: Retrieve Traffic Law
Actor: AI/RAG System

Description:
The system searches the traffic law knowledge base for relevant information.

### UC-04: Verify Legal Information
Actor: AI/RAG System

Description:
The system checks the retrieved information and its legal references before generating an answer.

### UC-05: Generate Answer
Actor: AI/RAG System

Description:
The system generates a user-friendly response based on verified retrieved information.

### UC-06: Deliver WhatsApp Response
Actor: WhatsApp Cloud API

Description:
The system sends the generated response to the user through WhatsApp.

### UC-07: Update Knowledge Base
Actor: Administrator

Description:
The administrator adds or updates verified traffic law documents and information.

## 3. Main Use Case Flow

1. User sends a question through WhatsApp.
2. WhatsApp Cloud API receives the message.
3. Backend receives and preprocesses the message.
4. AI/RAG system understands the question.
5. Relevant legal information is retrieved.
6. Retrieved information is checked.
7. AI generates an understandable answer.
8. Backend sends the response through WhatsApp.
9. User receives the answer.

## 4. Alternative Flow

If relevant legal information cannot be found:

1. The system identifies insufficient information.
2. The system avoids generating an unsupported legal answer.
3. The user receives a message explaining that verified information is unavailable.

## 5. System Scope

The system focuses on general Sri Lankan traffic law information, traffic violations, fines, penalties, road signs and driving regulations.

It does not provide professional legal advice.
