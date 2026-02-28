{
    'name': 'Việt hóa Đơn xin nghỉ việc',
    'version': '1.0',
    'category': 'Human Resources',
    'summary': 'Chuyển đổi ngôn ngữ sang Tiếng Việt cho module Resignation',
    'depends': ['hr_resignation', 'hr'],
    'data': [
        'views/hr_resignation_view.xml',
    ],
    'installable': True,
    'application': False,
}