from datetime import date, time

from pawpal_system import Owner, Pet, Schedule, ScheduleEntry, Scheduler, Task


def test_mark_complete_changes_task_status():
	task = Task("Give medication", 5, "high")

	assert task.completed is False

	task.mark_complete()

	assert task.completed is True


def test_completing_daily_task_adds_next_occurrence_to_same_pet():
	pet = Pet("Mochi", "dog")
	task = Task("Feed", 5, "high", frequency="daily")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert task.completed is True
	assert next_task is not None
	assert next_task.due_date == date(2026, 12, 9)
	assert next_task.completed is False
	assert next_task in pet.tasks


def test_reopening_recurring_task_removes_its_next_occurrence():
	pet = Pet("Mochi", "dog")
	task = Task("Feed", 5, "high", frequency="daily")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))
	assert next_task is not None
	assert next_task in pet.tasks

	pet.reopen_task(task, next_task)

	assert task.completed is False
	assert next_task not in pet.tasks
	assert pet.tasks == [task]


def test_schedule_sorts_generated_entries_by_assigned_start_time():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	pet = Pet("Mochi", "dog")
	walk = Task("Walk", 20, "high")
	breakfast = Task("Breakfast", 10, "medium")
	medication = Task("Medication", 5, "high")
	schedule = Schedule(date(2026, 12, 8), owner)
	schedule.entries = [
		ScheduleEntry(pet, walk, time(9, 15), "High priority"),
		ScheduleEntry(pet, breakfast, time(7, 30), "Medium priority"),
		ScheduleEntry(pet, medication, time(8, 5), "High priority"),
	]

	sorted_entries = schedule.sort_entries_by_time()

	assert [entry.task.title for entry in sorted_entries] == [
		"Breakfast",
		"Medication",
		"Walk",
	]
	# Sorting returns a new list and leaves the schedule's entries unchanged.
	assert [entry.task.title for entry in schedule.entries] == [
		"Walk",
		"Breakfast",
		"Medication",
	]


def test_schedule_filters_entries_by_completion_and_pet():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	mochi = Pet("Mochi", "dog")
	luna = Pet("Luna", "cat")
	open_task = Task("Walk", 20, "high")
	done_task = Task("Breakfast", 10, "medium", completed=True)
	other_pet_task = Task("Medication", 5, "high")
	schedule = Schedule(date(2026, 12, 8), owner)
	schedule.entries = [
		ScheduleEntry(mochi, open_task, time(8, 30), "High priority"),
		ScheduleEntry(mochi, done_task, time(8, 0), "Medium priority"),
		ScheduleEntry(luna, other_pet_task, time(8, 50), "High priority"),
	]

	filtered_entries = schedule.filter_entries(completed=False, pet_name="mochi")

	assert [entry.task.title for entry in filtered_entries] == ["Walk"]


def test_owner_filters_tasks_by_completion_and_pet_name():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	mochi = Pet("Mochi", "dog")
	luna = Pet("Luna", "cat")
	mochi.add_task(Task("Walk", 20, "high", completed=True))
	mochi.add_task(Task("Breakfast", 10, "medium"))
	luna.add_task(Task("Medication", 5, "high", completed=True))
	owner.add_pet(mochi)
	owner.add_pet(luna)

	assert [
		(task.title, pet.name)
		for pet, task in owner.filter_tasks(completed=True, pet_name="mochi")
	] == [("Walk", "Mochi")]
	assert [
		(task.title, pet.name)
		for pet, task in owner.filter_tasks(completed=False)
	] == [("Breakfast", "Mochi")]


def test_completing_weekly_task_adds_occurrence_seven_days_later():
	pet = Pet("Luna", "cat")
	task = Task("Grooming", 15, "medium", frequency="weekly")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert next_task is not None
	assert next_task.due_date == date(2026, 12, 15)
	assert next_task in pet.tasks


def test_completing_one_time_task_does_not_create_another_task():
	pet = Pet("Mochi", "dog")
	task = Task("Vet visit", 30, "high")
	pet.add_task(task)

	next_task = pet.complete_task(task, date(2026, 12, 8))

	assert next_task is None
	assert pet.tasks == [task]
	assert task.completed is True


def test_repeated_completion_does_not_create_duplicate_occurrences():
	pet = Pet("Mochi", "dog")
	task = Task("Feed", 5, "high", frequency="daily")
	pet.add_task(task)

	pet.complete_task(task, date(2026, 12, 8))
	second_occurrence = pet.complete_task(task, date(2026, 12, 8))

	assert second_occurrence is None
	assert len(pet.tasks) == 2


def test_adding_task_increases_pet_task_count():
	pet = Pet("Mochi", "dog")
	task = Task("Morning walk", 20, "high")

	initial_count = pet.task_count
	assert initial_count == 0

	pet.add_task(task)

	assert pet.task_count == initial_count + 1


def test_pet_can_store_and_remove_distinct_reusable_task_instances():
	pet = Pet("Mochi", "dog")
	first_task = Task("Walk", 20, "high")
	second_task = Task("Walk", 20, "high")

	pet.add_task(first_task)
	pet.add_task(second_task)
	pet.remove_task(second_task)

	assert pet.tasks == [first_task]


def test_schedule_combines_pets_within_owner_availability():
	owner = Owner("Jordan", time(8, 0), time(8, 35))
	mochi = Pet("Mochi", "dog")
	luna = Pet("Luna", "cat")
	mochi.add_task(Task("Morning walk", 20, "high"))
	luna.add_task(Task("Medication", 15, "medium"))
	owner.add_pet(mochi)
	owner.add_pet(luna)

	schedule = Scheduler().generate_schedule(owner, date(2026, 12, 8))

	assert [(entry.pet.name, entry.task.title) for entry in schedule.entries] == [
		("Mochi", "Morning walk"),
		("Luna", "Medication"),
	]
	assert [entry.start_time for entry in schedule.entries] == [
		time(8, 0),
		time(8, 20),
	]
	assert schedule.total_minutes() == 35


def test_schedule_skips_completed_and_future_due_tasks():
	owner = Owner("Jordan", time(8, 0), time(12, 0))
	pet = Pet("Mochi", "dog")
	completed_task = Task("Already done", 10, "high", completed=True)
	future_task = Task(
		"Tomorrow's feed", 5, "high", frequency="daily", due_date=date(2026, 12, 9)
	)
	due_task = Task(
		"Today's feed", 5, "medium", frequency="daily", due_date=date(2026, 12, 8)
	)
	pet.add_task(completed_task)
	pet.add_task(future_task)
	pet.add_task(due_task)
	owner.add_pet(pet)

	schedule = Scheduler().generate_schedule(owner, date(2026, 12, 8))

	assert [entry.task for entry in schedule.entries] == [due_task]
