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

	def filter_tasks(
		self,
		completed: bool | None = None,
		pet_name: str | None = None,
	) -> list[tuple[Pet, Task]]:
		"""Return this owner's tasks filtered by status and/or pet name."""
		matching_pet_name = pet_name.casefold() if pet_name is not None else None
		return [
			(pet, task)
			for pet in self.pets
			for task in pet.tasks
			if (completed is None or task.completed == completed)
			and (
				matching_pet_name is None
				or pet.name.casefold() == matching_pet_name
			)
		]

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
		if not any(existing_task is task for existing_task in self.tasks):
			self.tasks.append(task)

	def remove_task(self, task: Task) -> None:
		"""Remove a task if it is assigned to this pet."""
		for task_index, existing_task in enumerate(self.tasks):
			if existing_task is task:
				del self.tasks[task_index]
				break

	def complete_task(self, task: Task, completed_on: date | None = None) -> Task | None:
		"""Complete this pet's task and add its next occurrence, if it repeats."""
		if not any(owned_task is task for owned_task in self.tasks):
			raise ValueError("This task is not assigned to this pet.")

		next_task = task.mark_complete(completed_on)
		if next_task is not None:
			self.add_task(next_task)

		return next_task

	def reopen_task(self, task: Task, next_task: Task | None = None) -> None:
		"""Undo completion and remove the next occurrence created by that action."""
		if not any(owned_task is task for owned_task in self.tasks):
			raise ValueError("This task is not assigned to this pet.")

		task.completed = False
		if next_task is not None:
			self.remove_task(next_task)


@dataclass
class Task:
	title: str
	duration_minutes: int
	priority: str
	completed: bool = False
	frequency: str = "none"
	due_date: date | None = None

	def __post_init__(self) -> None:
		"""Validate task duration and repeat frequency."""
		if self.duration_minutes <= 0:
			raise ValueError("Task duration must be greater than zero.")
		if self.frequency not in {"none", "daily", "weekly"}:
			raise ValueError("Frequency must be 'none', 'daily', or 'weekly'.")

	def mark_complete(self, completed_on: date | None = None) -> Task | None:
		"""Complete the task and return its next occurrence, if it repeats."""
		# Do not create a duplicate occurrence if completion is recorded twice.
		if self.completed:
			return None

		self.completed = True
		if self.frequency == "none":
			return None

		# Let tests and callers provide the completion date; otherwise use today.
		next_due_date = completed_on or date.today()
		days_until_next = 1 if self.frequency == "daily" else 7
		next_due_date += timedelta(days=days_until_next)

		return Task(
			title=self.title,
			duration_minutes=self.duration_minutes,
			priority=self.priority,
			frequency=self.frequency,
			due_date=next_due_date,
		)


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
			if not task.completed
			and (task.due_date is None or task.due_date <= schedule_date)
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

	def sort_entries_by_time(self) -> list[ScheduleEntry]:
		"""Return generated schedule entries in chronological start-time order."""
		return sorted(self.entries, key=lambda entry: entry.start_time)

	def filter_entries(
		self,
		completed: bool | None = None,
		pet_name: str | None = None,
	) -> list[ScheduleEntry]:
		"""Filter this schedule's entries by completion status and pet name."""
		matching_pet_name = pet_name.casefold() if pet_name is not None else None
		return [
			entry
			for entry in self.sort_entries_by_time()
			if (completed is None or entry.task.completed == completed)
			and (
				matching_pet_name is None
				or entry.pet.name.casefold() == matching_pet_name
			)
		]

	def total_minutes(self) -> int:
		"""Return the total duration of scheduled tasks in minutes."""
		return sum(entry.task.duration_minutes for entry in self.entries)


@dataclass
class ScheduleEntry:
	pet: Pet
	task: Task
	start_time: time
	reason: str
	next_occurrence: Task | None = None
