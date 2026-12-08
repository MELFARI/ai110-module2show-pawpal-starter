from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta


@dataclass
class Owner:
	name: str
	available_start: time
	available_end: time
	preferences: dict[str, str] = field(default_factory=dict)
	pets: list[Pet] = field(default_factory=list)

	def add_pet(self, pet: Pet) -> None:
		"""Add a pet if it is not already owned."""
		if pet not in self.pets:
			self.pets.append(pet)

	def remove_pet(self, pet: Pet) -> None:
		"""Remove a pet if it is currently owned."""
		if pet in self.pets:
			self.pets.remove(pet)

	def set_availability(self, start: time, end: time) -> None:
		"""Set the owner's daily availability window."""
		if start >= end:
			raise ValueError("Availability end must be later than its start.")
		self.available_start = start
		self.available_end = end

	def set_preference(self, name: str, value: str) -> None:
		"""Store an owner scheduling preference."""
		self.preferences[name] = value


@dataclass
class Pet:
	name: str
	species: str
	tasks: list[Task] = field(default_factory=list)

	@property
	def task_count(self) -> int:
		"""Return how many tasks are assigned to this pet."""
		return len(self.tasks)

	def add_task(self, task: Task) -> None:
		"""Add a task if it is not already assigned to this pet."""
		if task not in self.tasks:
			self.tasks.append(task)

	def remove_task(self, task: Task) -> None:
		"""Remove a task if it is assigned to this pet."""
		if task in self.tasks:
			self.tasks.remove(task)


@dataclass
class Task:
	title: str
	duration_minutes: int
	priority: str
	completed: bool = False

	def __post_init__(self) -> None:
		"""Ensure the task has a positive duration."""
		if self.duration_minutes <= 0:
			raise ValueError("Task duration must be greater than zero.")

	def mark_complete(self) -> None:
		"""Mark this task as complete."""
		self.completed = True


class Scheduler:
	def generate_schedule(self, owner: Owner, schedule_date: date) -> Schedule:
		"""Build one schedule from all of the owner's pets' tasks."""
		if owner.available_start >= owner.available_end:
			raise ValueError("Owner availability must end after it starts.")

		priority_order = {"high": 0, "medium": 1, "low": 2}
		preferred_task = owner.preferences.get("preferred_task")

		# Keep each pet attached to its tasks while combining them into one queue.
		pet_tasks = [
			(pet, task)
			for pet in owner.pets
			for task in pet.tasks
		]

		# Stable sorting preserves pet/task order within preference and priority groups.
		tasks = sorted(
			pet_tasks,
			key=lambda pet_task: (
				pet_task[1].title != preferred_task,
				priority_order.get(
					pet_task[1].priority.lower(), len(priority_order)
				),
			),
		)

		available_until = datetime.combine(schedule_date, owner.available_end)
		current_time = datetime.combine(schedule_date, owner.available_start)
		schedule = Schedule(schedule_date, owner)

		for pet, task in tasks:
			finish_time = current_time + timedelta(minutes=task.duration_minutes)
			if finish_time > available_until:
				schedule.unscheduled_tasks.append((pet, task))
				continue

			reason = (
				"Owner preference"
				if task.title == preferred_task
				else f"{task.priority.capitalize()} priority"
			)
			schedule.entries.append(
				ScheduleEntry(pet, task, current_time.time(), reason)
			)
			current_time = finish_time

		return schedule


@dataclass
class Schedule:
	date: date
	owner: Owner
	entries: list[ScheduleEntry] = field(default_factory=list)
	unscheduled_tasks: list[tuple[Pet, Task]] = field(default_factory=list)

	def total_minutes(self) -> int:
		"""Return the total duration of scheduled tasks in minutes."""
		return sum(entry.task.duration_minutes for entry in self.entries)


@dataclass
class ScheduleEntry:
	pet: Pet
	task: Task
	start_time: time
	reason: str
