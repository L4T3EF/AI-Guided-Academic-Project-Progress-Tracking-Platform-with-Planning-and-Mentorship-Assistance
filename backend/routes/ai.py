from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, g
from backend.models import db, Project
from backend.routes.auth_helpers import can_access_project, jwt_required
from backend.services.ai_mentor import (
    GeminiConfigurationError,
    GeminiProviderError,
    GeminiResponseError,
    analyze_progress_and_suggest_next,
    recommend_project_milestones,
    chat_with_mentor,
    generate_weekly_report
)

ai_bp = Blueprint('ai', __name__, url_prefix='/api/ai')


def _accessible_project(project_id):
    if isinstance(project_id, bool):
        return None, (jsonify({'error': 'project_id must be a positive integer'}), 400)
    try:
        project_id = int(project_id)
    except (TypeError, ValueError):
        return None, (jsonify({'error': 'project_id must be a positive integer'}), 400)
    if project_id <= 0:
        return None, (jsonify({'error': 'project_id must be a positive integer'}), 400)
    project = db.session.get(Project, project_id)
    if project is None:
        return None, (jsonify({'error': 'Project not found'}), 404)
    if not can_access_project(g.current_user, project):
        return None, (jsonify({'error': 'Unauthorized to access this project'}), 403)
    return project, None


def _ai_failure(message, error):
    current_app.logger.exception('%s', message, exc_info=error)
    return jsonify({'error': message}), 502


@ai_bp.route('/status', methods=['GET'])
@jwt_required
def get_ai_status():
    api_key = current_app.config.get('GEMINI_API_KEY')
    model = current_app.config.get('GEMINI_MODEL')
    configured = bool(api_key and api_key != 'your_gemini_api_key_here')
    return jsonify({
        'configured': configured,
        'model': model,
        'message': 'Gemini API is ready for AI mentorship' if configured else 'Please set GEMINI_API_KEY in backend/.env'
    }), 200


@ai_bp.route('/analyze-progress', methods=['POST'])
@jwt_required
def analyze_progress():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = data.get('project_id')
    if not project_id:
        return jsonify({'error': 'project_id is required'}), 400
    project, access_error = _accessible_project(project_id)
    if access_error:
        return access_error

    try:
        result, status_code = analyze_progress_and_suggest_next(project.id)
        return jsonify(result), status_code
    except GeminiConfigurationError as error:
        return jsonify({'error': str(error), 'api_key_required': True}), 503
    except GeminiResponseError as error:
        return _ai_failure('Gemini returned an invalid analysis response.', error)
    except GeminiProviderError as error:
        return _ai_failure('Gemini analysis request failed.', error)


@ai_bp.route('/recommend-milestones', methods=['POST'])
@jwt_required
def recommend_milestones():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    values = {}
    for field in ('title', 'description', 'domain', 'start_date', 'deadline'):
        value = data.get(field, '')
        if not isinstance(value, str):
            return jsonify({'error': f'{field} must be text'}), 400
        values[field] = value.strip()
    title = values['title']
    description = values['description']
    domain = values['domain']
    start_date = values['start_date']
    deadline = values['deadline']

    if not title:
        return jsonify({'error': 'Project title is required'}), 400
    try:
        parsed_start_date = datetime.strptime(start_date, '%Y-%m-%d').date() if start_date else None
        parsed_deadline = datetime.strptime(deadline, '%Y-%m-%d').date() if deadline else None
        if parsed_start_date and parsed_deadline and parsed_deadline < parsed_start_date:
            return jsonify({'error': 'deadline cannot be earlier than start_date'}), 400
    except ValueError:
        return jsonify({'error': 'Dates must use YYYY-MM-DD format'}), 400

    try:
        milestones, status_code = recommend_project_milestones(title, description, domain, start_date, deadline)
        return jsonify({'recommendations': milestones}), status_code
    except GeminiConfigurationError as error:
        return jsonify({'error': str(error), 'api_key_required': True}), 503
    except GeminiResponseError as error:
        return _ai_failure('Gemini returned invalid milestone recommendations.', error)
    except GeminiProviderError as error:
        return _ai_failure('Gemini milestone recommendation request failed.', error)


@ai_bp.route('/chat', methods=['POST'])
@jwt_required
def chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = data.get('project_id')
    message = data.get('message')
    history = data.get('history', [])

    if not isinstance(message, str) or not message.strip():
        return jsonify({'error': 'Message cannot be empty'}), 400
    if not isinstance(history, list):
        return jsonify({'error': 'history must be an array'}), 400
    if len(message) > 4000:
        return jsonify({'error': 'message cannot exceed 4000 characters'}), 400
    if project_id is not None:
        project, access_error = _accessible_project(project_id)
        if access_error:
            return access_error
        project_id = project.id

    try:
        reply_data, status_code = chat_with_mentor(project_id, message.strip(), history)
        return jsonify(reply_data), status_code
    except GeminiConfigurationError as error:
        return jsonify({'error': str(error), 'api_key_required': True}), 503
    except GeminiResponseError as error:
        return _ai_failure('Gemini returned an invalid chat response.', error)
    except GeminiProviderError as error:
        return _ai_failure('Gemini chat request failed.', error)


@ai_bp.route('/weekly-report', methods=['POST'])
@jwt_required
def weekly_report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'A JSON object is required'}), 400
    project_id = data.get('project_id')

    if not project_id:
        return jsonify({'error': 'project_id is required'}), 400
    project, access_error = _accessible_project(project_id)
    if access_error:
        return access_error

    try:
        report_data, status_code = generate_weekly_report(project.id)
        return jsonify(report_data), status_code
    except GeminiConfigurationError as error:
        return jsonify({'error': str(error), 'api_key_required': True}), 503
    except GeminiResponseError as error:
        return _ai_failure('Gemini returned an invalid weekly report response.', error)
    except GeminiProviderError as error:
        return _ai_failure('Gemini weekly report request failed.', error)
