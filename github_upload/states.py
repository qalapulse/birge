from aiogram.fsm.state import State, StatesGroup


class ResumeSetup(StatesGroup):
    full_name = State()
    city = State()
    disability_info = State()
    skills = State()
    phone = State()


class ApplyVacancy(StatesGroup):
    message = State()


class AskQuestion(StatesGroup):
    question = State()


class AddVacancy(StatesGroup):
    title = State()
    company = State()
    category = State()
    work_format = State()
    city = State()
    salary = State()
    accessibility = State()
    description = State()
    contact = State()


class AdminReply(StatesGroup):
    text = State()
