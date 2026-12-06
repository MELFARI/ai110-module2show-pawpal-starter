from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time


@dataclass
class Owner:
	name: str
	available_start: time
	available_end: time
	preferences: dict[str, str] = field(default_factory=dict)
	pets: list[Pet] = field(default_factory=list)

	def add_pet(self, pet: Pet) -> None:
		pass

	def remove_pet(self, pet: Pet) -> None:
		pass

	def set_availability(self, start: time, end: time) -> None:
		pass

	def set_preference(self, name: str, value: str) -> None:
		pass


@dataclass
class Pet:
	name: str
	species: str
	tasks: list[Task] = field(default_factory=list)

	def add_task(self, task: Task) -> None:
		pass

	def remove_task(self, task: Task) -> None:
		pass


@dataclass
class Task:
	title: str
	duration_minutes: int
	priority: str


class Scheduler:
	def generate_schedule(self, owner: Owner, pet: Pet, schedule_date: date) -> Schedule:
		raise NotImplementedError


@dataclass
class Schedule:
	date: date
	owner: Owner
	pet: Pet
	entries: list[ScheduleEntry] = field(default_factory=list)
	unscheduled_tasks: list[Task] = field(default_factory=list)

	def total_minutes(self) -> int:
		raise NotImplementedError


@dataclass
class ScheduleEntry:
	task: Task
	start_time: time
	reason: str
