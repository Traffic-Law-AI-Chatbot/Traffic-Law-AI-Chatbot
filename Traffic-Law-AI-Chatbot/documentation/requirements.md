# Software Requirements Specification (SRS)

## Project Title
WhatsApp Based AI Chatbot for Traffic Law Information and Violation Assistance

## 1. Project Overview
The system aims to develop an AI-powered WhatsApp chatbot that provides accessible information about Sri Lankan traffic laws, traffic violations, fines, penalties and road regulations.

Users can ask questions using natural language through WhatsApp and receive understandable responses based on verified legal information.

## 2. Main Objectives
- Provide Sri Lankan traffic law information.
- Identify traffic violations and relevant penalties.
- Understand natural language questions.
- Retrieve relevant information from a verified traffic law knowledge base.
- Provide conversational assistance through WhatsApp.
- Improve public awareness of traffic laws.

## 3. Functional Requirements

### FR-01: Receive User Questions
The system must receive traffic-related questions through WhatsApp.

### FR-02: Understand User Questions
The AI system must understand natural language questions.

### FR-03: Traffic Law Information Retrieval
The system must retrieve relevant traffic law information from its knowledge base.

### FR-04: Violation Information
The system must provide information about traffic violations.

### FR-05: Fine and Penalty Information
The system must provide applicable fines and penalties based on verified legal sources.

### FR-06: Legal Source Verification
The system must identify relevant legal references and sources before generating responses.

### FR-07: Generate Responses
The system must generate understandable answers using AI and retrieved legal information.

### FR-08: WhatsApp Response
The system must send generated answers back to users through WhatsApp.

### FR-09: Out-of-Scope Questions
The system must identify questions unrelated to Sri Lankan traffic laws and respond appropriately.

## 4. Non-Functional Requirements

- Accuracy: Responses should be based on verified legal information.
- Reliability: The system should handle user questions consistently.
- Availability: The chatbot should support access at any time, subject to service availability.
- Performance: Responses should be delivered within a reasonable time.
- Security: API credentials and user information must be protected.
- Maintainability: Traffic law information should be easy to update.
- Usability: Users should be able to interact using simple natural language.

## 5. Knowledge Base Categories

1. Traffic Rules
2. Traffic Violations
3. Fines and Penalties
4. Road Signs
5. Driving Regulations
6. Frequently Asked Questions

## 6. Technology Stack

- Programming Language: Python
- Backend Framework: FastAPI
- AI Model: GPT API
- RAG Framework: LangChain
- Embedding Model: OpenAI Embeddings
- Vector Database: ChromaDB
- Messaging Platform: WhatsApp Cloud API

## 7. System Limitations

- The chatbot provides general traffic law information, not professional legal advice.
- Responses depend on the quality and availability of verified legal documents.
- The system should not invent legal provisions or penalties.
- The system should indicate when reliable information cannot be found.