import openai
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

from app.core.config import settings
from app.models.candidate import Candidate

class MessageTone(str, Enum):
    FORMAL = "formal"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"
    CASUAL = "casual"

class MessagePurpose(str, Enum):
    INITIAL_CONTACT = "initial_contact"
    FOLLOW_UP = "follow_up"
    INTERVIEW_INVITE = "interview_invite"
    THANK_YOU = "thank_you"
    REJECTION = "rejection"

class MessageGenerator:
    """Service for generating AI-powered recruitment messages."""
    
    def __init__(self):
        self.client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self._templates = {
            MessagePurpose.INITIAL_CONTACT: """
            Write a {tone} message to {candidate_name} about a potential {job_title} position at {company_name}.
            The message should be personalized based on the candidate's background and the job requirements.
            Keep it concise (2-3 paragraphs max) and include a clear call-to-action.
            """,
            MessagePurpose.FOLLOW_UP: """
            Write a {tone} follow-up message to {candidate_name} regarding the {job_title} position at {company_name}.
            The candidate was previously contacted but hasn't responded yet.
            Be polite and give them an easy way to respond or opt-out.
            """,
            MessagePurpose.INTERVIEW_INVITE: """
            Write a {tone} interview invitation message to {candidate_name} for the {job_title} position at {company_name}.
            Include available time slots and any preparation materials they might need.
            """,
        }
    
    async def generate_message(
        self,
        candidate: Candidate,
        job_title: str,
        purpose: MessagePurpose,
        tone: MessageTone = MessageTone.PROFESSIONAL,
        company_name: str = "our company",
        additional_context: Optional[str] = None
    ) -> str:
        """
        Generate a personalized message for a candidate using AI.
        
        Args:
            candidate: The candidate to message
            job_title: The job title to mention
            purpose: The purpose of the message
            tone: The tone of the message
            company_name: The name of your company
            additional_context: Any additional context for the message
            
        Returns:
            The generated message
        """
        # Build the prompt
        prompt = self._templates[purpose].format(
            tone=tone.value,
            candidate_name=candidate.first_name,
            job_title=job_title,
            company_name=company_name,
        )
        
        if additional_context:
            prompt += f"\nAdditional context: {additional_context}"
        
        # Add candidate information if available
        candidate_info = []
        if candidate.skills:
            candidate_info.append(f"Skills: {', '.join(candidate.skills)}")
        if candidate.experience_years:
            candidate_info.append(f"Experience: {candidate.experience_years} years")
        if candidate_info:
            prompt += f"\n\nCandidate information:\n" + "\n".join(candidate_info)
        
        # Generate the message using OpenAI
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a professional recruiter writing personalized messages to potential candidates. Be concise, professional, and engaging."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500,
            )
            
            message = response.choices[0].message.content.strip()
            return message
            
        except Exception as e:
            # Fallback to a generic message if AI generation fails
            return f"""
            Hello {candidate.first_name},
            
            I hope this message finds you well. I came across your profile and was impressed by your background in {candidate.skills[0] if candidate.skills else 'your field'}.
            
            I'm reaching out because we have an opening for a {job_title} position at {company_name} that I believe aligns well with your experience.
            
            Would you be open to a quick chat to discuss this opportunity further?
            
            Best regards,
            The Recruitment Team
            """.strip()
    
    async def generate_message_variations(
        self,
        candidate: Candidate,
        job_title: str,
        purpose: MessagePurpose,
        company_name: str = "our company",
        num_variations: int = 3
    ) -> list[str]:
        """
        Generate multiple variations of a message with different tones.
        
        Args:
            candidate: The candidate to message
            job_title: The job title to mention
            purpose: The purpose of the message
            company_name: The name of your company
            num_variations: Number of variations to generate (max 5)
            
        Returns:
            List of generated message variations
        """
        num_variations = min(max(1, num_variations), 5)  # Clamp between 1 and 5
        tones = list(MessageTone)[:num_variations]  # Get first N tones
        
        # Generate messages with different tones
        tasks = [
            self.generate_message(
                candidate=candidate,
                job_title=job_title,
                purpose=purpose,
                tone=tone,
                company_name=company_name
            )
            for tone in tones
        ]
        
        # Run all generations concurrently
        import asyncio
        messages = await asyncio.gather(*tasks)
        return messages
    
    async def analyze_candidate_fit(
        self,
        candidate: Candidate,
        job_description: str,
        required_skills: list[str],
        nice_to_have_skills: list[str] = None
    ) -> dict:
        """
        Analyze how well a candidate fits a job description.
        
        Args:
            candidate: The candidate to analyze
            job_description: The job description
            required_skills: List of required skills
            nice_to_have_skills: List of nice-to-have skills
            
        Returns:
            Dictionary with analysis results
        """
        prompt = f"""
        Analyze how well the following candidate fits the job description.
        
        Candidate Information:
        - Name: {candidate.first_name} {candidate.last_name}
        - Skills: {', '.join(candidate.skills) if candidate.skills else 'Not specified'}
        - Experience: {candidate.experience_years} years
        - Current/Previous Role: {candidate.current_title if candidate.current_title else 'Not specified'}
        
        Job Description:
        {job_description}
        
        Required Skills: {', '.join(required_skills) if required_skills else 'None specified'}
        Nice-to-Have Skills: {', '.join(nice_to_have_skills) if nice_to_have_skills else 'None'}
        
        Please provide a detailed analysis including:
        1. Overall fit score (1-100)
        2. Matching skills
        3. Missing required skills
        4. Matching nice-to-have skills
        5. Any potential concerns or red flags
        6. Recommended next steps
        
        Format your response as a JSON object with these fields:
        """
        
        # Add JSON schema to the prompt
        prompt += '''
        {
            "overall_score": 0-100,
            "matching_skills": ["skill1", "skill2"],
            "missing_required_skills": ["skill1", "skill2"],
            "matching_nice_to_have_skills": ["skill1", "skill2"],
            "concerns": ["concern1", "concern2"],
            "recommendation": "Your recommendation here"
        }
        '''
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are an AI recruitment assistant that analyzes candidate-job fit. Be objective and thorough in your analysis."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Lower temperature for more consistent results
                response_format={"type": "json_object"},
            )
            
            import json
            analysis = json.loads(response.choices[0].message.content)
            return analysis
            
        except Exception as e:
            # Fallback response if analysis fails
            return {
                "overall_score": 50,
                "matching_skills": [],
                "missing_required_skills": required_skills or [],
                "matching_nice_to_have_skills": [],
                "concerns": ["Unable to complete analysis due to an error"],
                "recommendation": "Review the candidate's profile manually."
            }
