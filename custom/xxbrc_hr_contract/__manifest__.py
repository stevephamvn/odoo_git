{
    'name': 'My HR Contract Custom',  # 
    'version': '1.0',
    'summary': 'Add K Coefficient to Contract',
    'author': 'Linh Hoang Kim',
    
    'depends': [
        'hr',
        'hr_contract',
    ],
    
    'data': [
        'views/my_hr_contract_views.xml', 
    ],
    
    'installable': True,
    'application': False,
    'auto_install': False,
}