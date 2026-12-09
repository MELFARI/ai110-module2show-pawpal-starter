from datetime import date, time

import streamlit as st

from pawpal_system import Owner, Pet, Scheduler, Task

st.set_page_config(page_title="PawPal+", page_icon="🐾", layout="centered")
st.title("🐾 PawPal+")

if "owner" not in st.session_state:
    st.session_state.owner = Owner("Jordan", time(8, 0), time(12, 0))
if "scheduler" not in st.session_state:
    st.session_state.scheduler = Scheduler()

owner = st.session_state.owner
scheduler = st.session_state.scheduler

st.subheader("Owner")
owner.name = st.text_input("Owner name", value=owner.name, key="owner_name").strip()

availability_col1, availability_col2 = st.columns(2)
with availability_col1:
    available_start = st.time_input(
        "Available from", value=owner.available_start, key="available_start"
    )
with availability_col2:
    available_end = st.time_input(
        "Available until", value=owner.available_end, key="available_end"
    )

availability_valid = available_start < available_end
if availability_valid:
    owner.set_availability(available_start, available_end)
else:
    st.error("Availability end must be later than its start.")

preferred_task = st.text_input(
    "Preferred task (optional)",
    value=owner.preferences.get("preferred_task", ""),
    key="preferred_task",
)
owner.set_preference("preferred_task", preferred_task.strip())

st.subheader("Pets")
with st.form("add_pet_form"):
    pet_name = st.text_input("Pet name")
    species = st.selectbox("Species", ["dog", "cat", "other"])
    add_pet_submitted = st.form_submit_button("Add pet")

if add_pet_submitted:
    pet_name = pet_name.strip()
    if not pet_name:
        st.error("Enter a name for the pet.")
    elif any(pet.name.casefold() == pet_name.casefold() for pet in owner.pets):
        st.error("A pet with that name has already been added.")
    else:
        owner.add_pet(Pet(pet_name, species))
        st.success(f"Added {pet_name}.")

st.subheader("Care tasks")
if owner.pets:
    with st.form("add_task_form"):
        pet_index = st.selectbox(
            "Assign task to",
            range(len(owner.pets)),
            format_func=lambda index: (
                f"{owner.pets[index].name} ({owner.pets[index].species})"
            ),
        )
        task_col1, task_col2, task_col3 = st.columns(3)
        with task_col1:
            task_title = st.text_input("Task title")
        with task_col2:
            duration = st.number_input(
                "Duration (minutes)", min_value=1, max_value=240, value=20
            )
        with task_col3:
            priority = st.selectbox("Priority", ["low", "medium", "high"], index=2)
        task_time = st.time_input("Task time", value=time(8, 0))
        frequency = st.selectbox("Repeat", ["Never", "Daily", "Weekly"])
        add_task_submitted = st.form_submit_button("Add task")

    if add_task_submitted:
        task_title = task_title.strip()
        if not task_title:
            st.error("Enter a title for the task.")
        else:
            pet = owner.pets[pet_index]
            pet.add_task(
                Task(
                    task_title,
                    int(duration),
                    priority,
                    time=task_time.strftime("%H:%M"),
                    frequency=frequency.lower() if frequency != "Never" else "none",
                )
            )
            st.success(f"Added {task_title} to {pet.name}'s tasks.")

    for pet in owner.pets:
        with st.expander(f"{pet.name} ({pet.species}) - {pet.task_count} tasks"):
            if pet.tasks:
                # Iterate over a snapshot because completing a repeating task adds another.
                for task_index, task in enumerate(list(pet.tasks)):
                    repeat_label = (
                        task.frequency.capitalize()
                        if task.frequency != "none"
                        else "One-time"
                    )
                    due_label = (
                        f" · Due {task.due_date:%b %d}"
                        if task.due_date is not None
                        else ""
                    )
                    task_label = (
                        f"{task.time} · {task.title} · {task.duration_minutes} min · "
                        f"{task.priority.capitalize()} · {repeat_label}{due_label}"
                    )
                    is_checked = st.checkbox(
                        task_label,
                        value=task.completed,
                        disabled=task.completed,
                        key=f"task_complete_{owner.pets.index(pet)}_{task_index}",
                    )

                    if is_checked and not task.completed:
                        pet.complete_task(task, date.today())
                        # Re-render now so a new recurring occurrence appears immediately.
                        st.rerun()
            else:
                st.caption("No care tasks added yet.")
else:
    st.info("Add a pet before adding care tasks.")

st.subheader("Today's schedule")
if not owner.pets:
    st.info("Add a pet and care tasks to generate a schedule.")
elif st.button("Generate schedule", disabled=not availability_valid):
    schedule = scheduler.generate_schedule(owner, date.today())

    # Show each pet's care on the same timeline for the owner's available hours.
    if schedule.entries:
        st.table(
            [
                {
                    "Start": entry.start_time.strftime("%I:%M %p"),
                    "Pet": entry.pet.name,
                    "Task": entry.task.title,
                    "Duration (min)": entry.task.duration_minutes,
                    "Reason": entry.reason,
                }
                for entry in schedule.entries
            ]
        )
        st.caption(f"Planned care time: {schedule.total_minutes()} minutes")
    else:
        st.info("No tasks fit into this availability window.")

    if schedule.unscheduled_tasks:
        st.warning(
            "Could not fit: "
            + ", ".join(
                f"{task.title} ({pet.name})"
                for pet, task in schedule.unscheduled_tasks
            )
        )
