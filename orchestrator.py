import os
import logging
from crewai import Agent, Task, Crew, Process, LLM
from environment import bootstrap_disaster_zone

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(asctime)s - %(message)s')

def initialize_llm_engine():
    # API key kontrolü. Yoksa pipeline'ı başlamadan kesiyoruz.
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY missing in environment variables. "
            "Set it via terminal: $env:GROQ_API_KEY='your_api_key'"
        )
    
    try:
        # Langchain yerine CrewAI'ın native LLM wrapper'ını kullanıyoruz.
        # 'groq/' prefix'i LiteLLM motoruna isteği nereye yönlendireceğini söyler.
        return LLM(
            model="groq/llama-3.3-70b-versatile",
            api_key=api_key,
            temperature=0.0
        )
    except Exception as llm_init_err:
        logging.critical(f"Failed to initialize Groq LLM engine: {llm_init_err}")
        raise

def orchestrate_rescue_operation():
    llm_engine = initialize_llm_engine()
    
    try:
        zone_state = bootstrap_disaster_zone(mission_count=5)
        environment_context = str(zone_state)
    except Exception as env_err:
        logging.critical(f"Disaster zone bootstrap failed: {env_err}")
        return

    # Agent'ların kendi kendilerine görev uydurmalarını veya birbirlerinin rollerini üstlenmelerini engellemek için delegation kapalı.
    strategic_planner_agent = Agent(
        role='Disaster Recovery Strategic Planner',
        goal='Analyze the given disaster zone state and output a strictly prioritized rescue sequence.',
        backstory='Expert emergency manager. You evaluate tasks based on priority (high > medium > low). You do NOT assign robots.',
        verbose=True,
        allow_delegation=False,
        llm=llm_engine
    )

    resource_assignment_agent = Agent(
        role='Robotic Resource Allocator',
        goal='Match available rescue units to the tasks prioritized by the Planner based on their primary capabilities.',
        backstory='Logistics expert. You know that search/mapping robots cannot remove heavy debris. Each task gets exactly ONE unit.',
        verbose=True,
        allow_delegation=False,
        llm=llm_engine
    )

    quality_assurance_critic = Agent(
        role='Operations Critic and Validator',
        goal='Evaluate the assignment plan. Ensure no high-priority task is delayed and capabilities strictly match.',
        backstory='Strict compliance auditor. You reject inefficient or physically impossible assignments and propose the final corrected plan.',
        verbose=True,
        allow_delegation=False,
        llm=llm_engine
    )
    
    # Task'ler context parametresi ile zincirleniyor. Böylece verinin Agent'lar arasında A->B->C şeklinde akması garanti ediliyor.
    planning_phase = Task(
        description=f'Analyze this environment data: {environment_context}. Output a step-by-step ordered list of tasks based on priority.',
        expected_output='A structured plan listing Mission IDs and descriptions in execution order.',
        agent=strategic_planner_agent
    )

    allocation_phase = Task(
        description='Take the prioritized plan. Assign exactly ONE rescue unit to each mission. Consider unit capabilities and speeds.',
        expected_output='A mapping list of Mission IDs to Rescue Unit IDs with a 1-sentence justification for each.',
        agent=resource_assignment_agent,
        context=[planning_phase] 
    )

    validation_phase = Task(
        description='Review the allocation phase. Identify any bottlenecks, capability mismatches, or priority violations. Fix them and output the FINAL deployable plan.',
        expected_output='The final, validated, and optimized rescue execution plan ready for robot deployment.',
        agent=quality_assurance_critic,
        context=[allocation_phase]
    )

    rescue_crew = Crew(
        agents=[strategic_planner_agent, resource_assignment_agent, quality_assurance_critic],
        tasks=[planning_phase, allocation_phase, validation_phase],
        process=Process.sequential 
    )

    try:
        logging.info("Initiating Rescue Operation Pipeline...")
        final_execution_plan = rescue_crew.kickoff()
        
        print("\n" + "="*60)
        print("FINAL APPROVED RESCUE PLAN (READY FOR ROBOT EXECUTION)")
        print("="*60)
        print(final_execution_plan)
        
    except Exception as execution_err:
        logging.error(f"Pipeline execution failed during agent consensus: {execution_err}")
        raise

if __name__ == "__main__":
    orchestrate_rescue_operation()