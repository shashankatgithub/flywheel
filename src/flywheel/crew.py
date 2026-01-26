from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List

from flywheel.tools import (
    AssembleVideoTool,
    CreateScenesTool,
    GenerateNarrationAudioTool,
    GenerateSceneImagesTool,
)
# If you want to run a snippet of code before or after the crew starts,
# you can use the @before_kickoff and @after_kickoff decorators
# https://docs.crewai.com/concepts/crews#example-crew-class-with-decorators

@CrewBase
class Flywheel():
    """Flywheel crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    # Learn more about YAML configuration files here:
    # Agents: https://docs.crewai.com/concepts/agents#yaml-configuration-recommended
    # Tasks: https://docs.crewai.com/concepts/tasks#yaml-configuration-recommended
    
    # If you would like to add tools to your agents, you can learn more about it here:
    # https://docs.crewai.com/concepts/agents#agent-tools
    @agent
    def topic_strategist(self)-> Agent:
        return Agent(config=self.agents_config['topic_strategist'], verbose=True)  # type: ignore[index]

    @agent
    def research_analyst(self) -> Agent:
        return Agent(config=self.agents_config['research_analyst'], verbose=True)  # type: ignore[index]

    @agent
    def storyline_analyst(self) -> Agent:
        return Agent(config=self.agents_config['storyline_analyst'], verbose=True)  # type: ignore[index]

    @agent
    def scriptwriter(self) -> Agent:
        return Agent(config=self.agents_config['scriptwriter'], verbose=True)  # type: ignore[index]

    @agent
    def script_editor(self) -> Agent:
        return Agent(config=self.agents_config['script_editor'], verbose=True)  # type: ignore[index]

    @agent
    def creative_producer(self) -> Agent:
        return Agent(config=self.agents_config['creative_producer'], verbose=True)  # type: ignore[index]

    @agent
    def scene_director(self) -> Agent:
        return Agent(
            config=self.agents_config['scene_director'], # type: ignore[index]
            tools=[CreateScenesTool()],
            verbose=True
        )

    @agent
    def visual_generator(self) -> Agent:
        return Agent(
            config=self.agents_config['visual_generator'], # type: ignore[index]
            tools=[GenerateSceneImagesTool()],
            verbose=True,
        )

    @agent
    def audio_producer(self) -> Agent:
        return Agent(
            config=self.agents_config['audio_producer'], # type: ignore[index]
            tools=[GenerateNarrationAudioTool()],
            verbose=True,
        )

    @agent
    def video_assembler(self) -> Agent:
        return Agent(
            config=self.agents_config['video_assembler'], # type: ignore[index]
            tools=[AssembleVideoTool()],
            verbose=True,
        )

    @task
    def discover_topics_task(self) -> Task:
        return Task(
            config=self.tasks_config['discover_topics_task'], # type: ignore[index]
        )

    @task
    def score_topics_task(self) -> Task:
        return Task(
            config=self.tasks_config['score_topics_task'], # type: ignore[index]
        )

    @task
    def research_storylines_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_storylines_task'], # type: ignore[index]
        )
    
    @task
    def score_storylines_task(self) -> Task:
        return Task(
            config=self.tasks_config['score_storylines_task'], # type: ignore[index]
        )

    @task
    def select_storyline_task(self) -> Task:
        
        return Task(
            config=self.tasks_config['select_storyline_task'], # type: ignore[index]
        )

    @task
    def write_script_task(self) -> Task:
        return Task(
            config=self.tasks_config['write_script_task'], # type: ignore[index]
        )

    @task
    def critique_script_task(self) -> Task:
        return Task(
            config=self.tasks_config['critique_script_task'], # type: ignore[index]
        )

    @task
    def revise_script_task(self) -> Task:
        return Task(
            config=self.tasks_config['revise_script_task'], # type: ignore[index]
        )

    @task
    def human_approval_task(self) -> Task:
        return Task(
            config=self.tasks_config['human_approval_task'], # type: ignore[index]
        )
    
    @task
    def handoff_to_production_task(self) -> Task:
        return Task(
            config=self.tasks_config['handoff_to_production_task'], # type: ignore[index]
        )
    
    
    @task
    def create_scenes_task(self) -> Task:
        return Task(config=self.tasks_config['create_scenes_task'])  # type: ignore[index]
    
    @task
    def generate_audio_task(self) -> Task:
        return Task(config=self.tasks_config['generate_audio_task'])  # type: ignore[index]

    @task
    def generate_visuals_task(self) -> Task:
        return Task(config=self.tasks_config['generate_visuals_task'])  # type: ignore[index]

    @task
    def assemble_video_task(self) -> Task:
        return Task(config=self.tasks_config['assemble_video_task'])  # type: ignore[index]

    @crew
    def crew(self) -> Crew:
        """Creates the Flywheel crew"""
        # To learn how to add knowledge sources to your crew, check out the documentation:
        # https://docs.crewai.com/concepts/knowledge#what-is-knowledge

        return Crew(
            agents=self.agents, # Automatically created by the @agent decorator
            tasks=self.tasks, # Automatically created by the @task decorator
            process=Process.sequential,
            verbose=True,
            # process=Process.hierarchical, # In case you wanna use that instead https://docs.crewai.com/how-to/Hierarchical/
        )
