"""
RenoveJá+ - Utils Package
"""

from .validators import (
    validate_cpf,
    validate_crm,
    validate_coren,
    validate_password_strength,
    validate_base64_image,
    validate_email,
    validate_phone,
    sanitize_string
)

from .auth import (
    hash_password,
    verify_password,
    generate_token,
    get_token_expiry,
    extract_token,
    get_current_user,
    require_role,
    require_admin,
    require_doctor,
    require_nurse,
    require_medical_staff
)

from .helpers import (
    generate_uuid,
    now_iso,
    serialize_datetime,
    get_prescription_price,
    get_exam_price,
    calculate_consultation_price,
    get_price,
    generate_pix_code,
    format_currency,
    mask_cpf,
    mask_email,
    truncate_string
)

__all__ = [
    # Validators
    'validate_cpf',
    'validate_crm',
    'validate_coren',
    'validate_password_strength',
    'validate_base64_image',
    'validate_email',
    'validate_phone',
    'sanitize_string',
    # Auth
    'hash_password',
    'verify_password',
    'generate_token',
    'get_token_expiry',
    'extract_token',
    'get_current_user',
    'require_role',
    'require_admin',
    'require_doctor',
    'require_nurse',
    'require_medical_staff',
    # Helpers
    'generate_uuid',
    'now_iso',
    'serialize_datetime',
    'get_prescription_price',
    'get_exam_price',
    'calculate_consultation_price',
    'get_price',
    'generate_pix_code',
    'format_currency',
    'mask_cpf',
    'mask_email',
    'truncate_string',
]
