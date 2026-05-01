# The Invisible Healer - Project Scope

## Overview

**The Invisible Healer** is an AI-powered health chatbot platform designed to help users understand their symptoms and receive personalized health recommendations. The system serves as an educational health information tool that guides users through symptom identification using natural conversation.

> **Important Disclaimer**: This platform is designed to provide health information and education only. It is NOT a diagnostic tool and always recommends users consult qualified healthcare providers for medical advice.

---

## Project Objectives

1. Provide an accessible, conversational interface for users to describe health symptoms
2. Deliver personalized health recommendations including remedies, products, and dietary suggestions
3. Enable medical professionals to manage and maintain a comprehensive health knowledge base
4. Educate users about potential health issues while encouraging professional medical consultation

---

## Target Users

### Primary Users

| User Type | Description |
|-----------|-------------|
| **General Public** | Individuals seeking health information and symptom guidance |
| **Medical Professionals / Content Managers** | Administrators who manage the health knowledge base |

### Secondary Stakeholders

- Healthcare organizations seeking symptom guidance tools
- Educational platforms integrating health chatbot functionality
- Telemedicine providers supplementing doctor consultations

---

## Core Features

### 1. Public Chatbot Interface

- Natural language conversation for symptom description
- Two interaction modes:
  - **Conversational Flow**: AI-guided questioning for natural dialogue
  - **Structured Q&A**: Step-by-step questionnaire format
- Personalized health recommendations based on confirmed symptoms
- Chat history management and session persistence
- User preferences and settings

### 2. Admin Management Panel

- Dashboard with real-time analytics and content distribution insights
- Complete management of health knowledge base entities:
  - **Health Issues** - Diseases and conditions
  - **Symptoms** - Including follow-up questions for clarification
  - **Remedies** - Home remedies with instructions
  - **Products** - Commercial health products
  - **Foods** - Dietary recommendations with nutritional data
  - **Food Categories** - Classification system for foods
  - **Red Flags** - Urgent health warnings requiring immediate attention
  - **Categories** - General entity classification
- Content status management (draft, published, deprecated)
- Image upload capabilities for visual content
- Relationship management between entities (e.g., which symptoms indicate which conditions)

### 3. Recommendation Engine

- Intelligent matching of symptoms to potential health issues
- Personalized suggestions for:
  - Home remedies
  - Health products
  - Dietary recommendations
- Red flag alerts for serious symptom combinations

---

## System Architecture

### Application Structure

| Component | Purpose |
|-----------|---------|
| **Chatbot Frontend** | Public-facing user interface for health consultations |
| **Admin Frontend** | Management interface for content administrators |
| **Backend API** | Shared REST API serving both applications |

### Key Technical Capabilities

- AI-powered natural language processing for symptom understanding
- Multi-level intelligent caching for optimized performance
- Secure authentication and authorization
- Rate limiting for API protection
- Cloud-based file storage for media content
- Relational database with data security policies

---

## Technology Stack

### Backend
- Python with FastAPI framework
- PostgreSQL database (via Supabase)
- OpenAI API for natural language processing
- RESTful API architecture

### Frontend
- React with TypeScript
- Modern responsive design with TailwindCSS
- Real-time data fetching and caching
- Accessible UI components

### Infrastructure
- Cloud-hosted frontend and backend
- Managed database with built-in security
- CDN for static assets

---

## Security Considerations

- JWT-based authentication
- Role-based access control
- API rate limiting
- Database row-level security
- Security headers implementation
- Encrypted data transmission (HTTPS)

---

## Future Roadmap

### Planned Features
- Enhanced user management system
- Advanced roles and permissions
- Expanded analytics dashboard
- Mobile application support
- Multi-language support

### Continuous Improvement
- Automated testing implementation
- Performance optimization
- Knowledge base expansion
- User experience enhancements

---

## Conclusion

The Invisible Healer aims to bridge the gap between users seeking health information and professional medical guidance. By providing an intelligent, accessible platform for symptom exploration and health education, the project empowers individuals to make informed decisions about their health while always emphasizing the importance of professional medical consultation.

---

*Document Version: 1.0*
*Last Updated: January 2026*
